import uuid
from typing import Dict, Any
from uuid import UUID
import logging
import time
from knowledge_service.domain.models.enums import AgentType, ChunkingStrategy
from knowledge_service.application.adapters.base import BaseAdapter
from knowledge_service.application.adapters.research_adapter import ResearchAdapter
from knowledge_service.application.adapters.code_adapter import CodeAdapter
from knowledge_service.application.adapters.document_analysis_adapter import DocumentAnalysisAdapter
from knowledge_service.application.adapters.document_generator_adapter import DocumentGeneratorAdapter
from knowledge_service.application.adapters.visualization_adapter import VisualizationAdapter
from knowledge_service.core.chunking.factory import ChunkFactory
from knowledge_service.infrastructure.embeddings.sentence_transformer_provider import SentenceTransformerEmbeddingProvider
from knowledge_service.infrastructure.database.session import async_session_maker
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
from knowledge_service.core.retrieval.bm25 import BM25IndexManager

logger = logging.getLogger(__name__)

class IngestionService:
    """
    Orchestrates the ingestion pipeline.
    """
    def __init__(self):
        self.chunk_factory = ChunkFactory()
        self.embedding_provider = SentenceTransformerEmbeddingProvider()
        self.uow = SQLAlchemyUnitOfWork(async_session_maker)
        self.bm25_manager = BM25IndexManager()
        
        self.adapters: Dict[AgentType, BaseAdapter] = {
            AgentType.RESEARCH: ResearchAdapter(),
            AgentType.CODE: CodeAdapter(),
            AgentType.DOCUMENT_ANALYSIS: DocumentAnalysisAdapter(),
            AgentType.DOCUMENT_GENERATOR: DocumentGeneratorAdapter(),
            AgentType.VISUALIZATION: VisualizationAdapter()
        }

    def _detect_agent(self, payload: Dict[str, Any]) -> AgentType:
        agent_str = payload.get("source_agent", "").upper()
        try:
            return AgentType[agent_str]
        except KeyError:
            # Fallback heuristic based on payload contents if not explicitly stated
            if "code_snippets" in payload or "repository" in payload:
                return AgentType.CODE
            if "chart_description" in payload or "insights" in payload:
                return AgentType.VISUALIZATION
            if "invoice_number" in payload or "extracted_text" in payload:
                return AgentType.DOCUMENT_ANALYSIS
            if "report_sections" in payload:
                return AgentType.DOCUMENT_GENERATOR
            return AgentType.RESEARCH

    async def ingest(self, raw_payload: Dict[str, Any]) -> Dict[str, Any]:
        start_time = time.time()
        execution_id = raw_payload.get("request_id", str(uuid.uuid4()))
        logger.info(f"[Ingestion Start] execution_id={execution_id} payload_keys={list(raw_payload.keys())}")
        
        agent_type = self._detect_agent(raw_payload)
        logger.info(f"[Adapter Selected] execution_id={execution_id} agent_type={agent_type.name}")
        adapter = self.adapters.get(agent_type)
        
        if not adapter:
            logger.error(f"[Ingestion Failed] execution_id={execution_id} error=No adapter found for {agent_type}")
            raise ValueError(f"No adapter found for agent type: {agent_type}")
            
        # 1. Normalize Payload via Adapter
        knowledge_doc = adapter.adapt(raw_payload)
        
        # 2. Chunking
        chunker = self.chunk_factory.get_chunker(knowledge_doc.chunking_strategy)
        logger.info(f"[Chunker Selected] execution_id={execution_id} strategy={knowledge_doc.chunking_strategy.name}")
        raw_chunks = chunker.chunk(
            text=knowledge_doc.searchable_content,
            document_id=knowledge_doc.knowledge_id,
            metadata=knowledge_doc.metadata
        )
        logger.info(f"[Chunking Complete] execution_id={execution_id} chunk_count={len(raw_chunks)}")
        
        # 3. Generate Embeddings in batch
        texts_to_embed = [rc["chunk_text"] for rc in raw_chunks]
        embeddings_res = []
        if texts_to_embed:
            logger.info(f"[Embedding Start] execution_id={execution_id} batch_size={len(texts_to_embed)}")
            embeddings_res = await self.embedding_provider.embed_many(texts_to_embed)
            logger.info(f"[Embedding Complete] execution_id={execution_id} embeddings_generated={len(embeddings_res)}")
            
        # 4. Database Transaction
        logger.info(f"[Transaction Start] execution_id={execution_id}")
        async with self.uow:
            # Save Document
            await self.uow.documents.bulk_insert([knowledge_doc])
            
            # Save Chunks and Embeddings (using the repos)
            from knowledge_service.domain.models.chunk import Chunk
            chunks_to_insert = []
            for idx, rc in enumerate(raw_chunks):
                chunk = Chunk(
                    id=uuid.uuid4(),
                    document_id=knowledge_doc.knowledge_id,
                    chunk_text=rc["chunk_text"],
                    chunk_index=rc["chunk_index"],
                    metadata=rc.get("metadata", {})
                )
                chunks_to_insert.append(chunk)
                
            await self.uow.chunks.bulk_insert(chunks_to_insert)
            
            # Save Vectors
            if embeddings_res and chunks_to_insert:
                from knowledge_service.domain.models.chunk import Embedding
                from knowledge_service.config.embedding import embedding_settings
                embeddings_to_insert = []
                for i, chunk in enumerate(chunks_to_insert):
                    if i < len(embeddings_res):
                        embeddings_to_insert.append(Embedding(
                            id=uuid.uuid4(),
                            chunk_id=chunk.id,
                            embedding=embeddings_res[i].embedding,
                            provider="sentence_transformers",
                            model_name=embedding_settings.model_name,
                            model_version=embeddings_res[i].model_version,
                            embedding_dimensions=embeddings_res[i].dimensions
                        ))
                await self.uow.embeddings.bulk_insert(embeddings_to_insert)
            
            # Commit Transaction
            await self.uow.commit()
            logger.info(f"[Database Commit] execution_id={execution_id} document_id={knowledge_doc.knowledge_id}")
            
        # 5. Background BM25 Index Refresh
        # We trigger this outside the transaction so failures don't roll back the DB.
        try:
            logger.info(f"[BM25 Refresh Triggered] execution_id={execution_id}")
            await self.bm25_manager.mark_dirty_and_rebuild()
        except Exception as e:
            logger.error(f"[BM25 Refresh Failed] execution_id={execution_id} error={e}")
            
        logger.info(f"[Ingestion Complete] execution_id={execution_id}")
        
        # Get embedding settings for metadata
        from knowledge_service.config.embedding import embedding_settings
        
        return {
            "id": str(knowledge_doc.knowledge_id),
            "adapter_name": adapter.__class__.__name__,
            "chunking_strategy": knowledge_doc.chunking_strategy.name,
            "chunks_created": len(raw_chunks),
            "embedding_count": len(embeddings_res) if 'embeddings_res' in locals() else 0,
            "embedding_model": embedding_settings.model_name,
            "dimensions": embedding_settings.dimensions,
            "latency": round((time.time() - start_time) * 1000)
        }
