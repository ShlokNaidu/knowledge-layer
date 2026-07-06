import uuid
from typing import Dict, Any
from uuid import UUID
import logging
import time
from knowledge_service.application.adapters.base import BaseAdapter
from knowledge_service.application.adapters.research_adapter import ResearchAdapter
from knowledge_service.application.adapters.code_adapter import CodeAdapter
from knowledge_service.application.adapters.document_analysis_adapter import DocumentAnalysisAdapter
from knowledge_service.application.adapters.document_generator_adapter import DocumentGeneratorAdapter
from knowledge_service.application.adapters.visualization_adapter import VisualizationAdapter
from knowledge_service.domain.models.enums import AgentType
from knowledge_service.infrastructure.embeddings.sentence_transformer_provider import SentenceTransformerEmbeddingProvider
from knowledge_service.infrastructure.database.session import async_session_maker
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
from knowledge_service.core.retrieval.bm25 import BM25IndexManager
from knowledge_service.services.document_processing.processor import DocumentProcessor

from knowledge_service.services.document_processing.analysis_engine import AnalysisEngine
from knowledge_service.services.document_processing.decision_engine import DecisionEngine
from knowledge_service.core.chunking.pipeline import ChunkingPipeline
from knowledge_service.services.document_processing.hierarchical_summarizer import TrueHierarchicalSummarizer
from knowledge_service.domain.models.traces import ExplainabilityReport

logger = logging.getLogger(__name__)

class IngestionService:
    def __init__(self):
        self.embedding_provider = SentenceTransformerEmbeddingProvider()
        self.uow = SQLAlchemyUnitOfWork(async_session_maker)
        self.bm25_manager = BM25IndexManager()
        self.document_processor = DocumentProcessor()
        
        # New Pipeline Components
        self.analysis_engine = AnalysisEngine()
        self.decision_engine = DecisionEngine()
        self.chunking_pipeline = ChunkingPipeline()
        self.hierarchical_summarizer = TrueHierarchicalSummarizer()
        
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
            if "code_snippets" in payload or "repository" in payload:
                return AgentType.CODE
            if "chart_description" in payload or "insights" in payload:
                return AgentType.VISUALIZATION
            if "invoice_number" in payload or "document_analysis_metrics" in payload:
                return AgentType.DOCUMENT_ANALYSIS
            if "report_sections" in payload:
                return AgentType.DOCUMENT_GENERATOR
            return AgentType.UNKNOWN

    async def ingest(self, raw_payload: Dict[str, Any], task_id: str = None) -> Dict[str, Any]:
        start_time = time.time()
        execution_id = raw_payload.get("request_id", str(uuid.uuid4()))
        logger.info(f"[Ingestion Start] execution_id={execution_id} task_id={task_id}")
        
        from knowledge_service.api.endpoints.progress import task_tracker
        def update_progress(status: str, percent: int):
            if task_id and task_id in task_tracker:
                task_tracker[task_id]["status"] = status
                task_tracker[task_id]["progress"] = percent
        
        update_progress("Detecting agent...", 5)
        agent_type = self._detect_agent(raw_payload)
        adapter = self.adapters.get(agent_type, ResearchAdapter())
        
        # 1. Document Processing
        update_progress("Processing document...", 10)
        raw_content = raw_payload.get("content", str(raw_payload))
        raw_bytes = raw_content.encode('utf-8')
        content_type = "application/json" if raw_content.strip().startswith("{") else "text/plain"
            
        norm_doc = self.document_processor.process(raw_bytes, content_type)
        
        # 2. Stage 1: Analysis Engine
        update_progress("Analyzing document structure...", 20)
        analysis_trace = self.analysis_engine.analyze(norm_doc.text, metadata=norm_doc.metadata)
        
        # 3. Stage 2: Decision Engine (Chunking)
        update_progress("Determining optimal chunking strategy...", 30)
        decision_trace = self.decision_engine.decide_chunking(analysis_trace)
        
        # Inject traces into payload for adapter
        raw_payload["content"] = norm_doc.text
        if "metadata" not in raw_payload:
            raw_payload["metadata"] = {}
        raw_payload["metadata"].update(norm_doc.metadata)
        raw_payload["metadata"]["analysis_trace"] = analysis_trace.model_dump()
        raw_payload["metadata"]["decision_trace"] = decision_trace.model_dump()
        
        knowledge_doc = adapter.adapt(raw_payload)
        
        # 4. Multi-Stage Chunking Pipeline
        update_progress("Chunking document text...", 40)
        raw_chunks, chunking_trace = self.chunking_pipeline.execute(
            text=knowledge_doc.searchable_content,
            document_id=knowledge_doc.knowledge_id,
            metadata=knowledge_doc.metadata,
            strategies=decision_trace.chunking_pipeline
        )
        knowledge_doc.metadata["chunking_trace"] = chunking_trace.model_dump()
        
        # 5. True Hierarchical Summarization (Background generation possible, awaiting for now)
        update_progress("Generating hierarchical summary...", 60)
        chunk_texts = [rc["chunk_text"] for rc in raw_chunks]
        hierarchical_summary = await self.hierarchical_summarizer.summarize_hierarchical(chunk_texts)
        knowledge_doc.metadata["hierarchical_summary"] = hierarchical_summary
        
        # 6. Embeddings (with batching support in provider)
        update_progress("Generating vector embeddings...", 75)
        embeddings_res = []
        if chunk_texts:
            embeddings_res = await self.embedding_provider.embed_many(chunk_texts, batch_size=32)
            
        # 7. Database Transaction
        update_progress("Saving to database...", 90)
        async with self.uow:
            await self.uow.documents.bulk_insert([knowledge_doc])
            
            from knowledge_service.domain.models.chunk import Chunk
            chunks_to_insert = []
            for idx, rc in enumerate(raw_chunks):
                chunks_to_insert.append(Chunk(
                    id=uuid.uuid4(),
                    document_id=knowledge_doc.knowledge_id,
                    chunk_text=rc["chunk_text"],
                    chunk_index=rc["chunk_index"],
                    metadata=rc.get("metadata", {})
                ))
                
            await self.uow.chunks.bulk_insert(chunks_to_insert)
            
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
            
            await self.uow.commit()
            
        # 8. Background BM25 Index Refresh
        update_progress("Rebuilding keyword search index...", 95)
        try:
            await self.bm25_manager.mark_dirty_and_rebuild()
        except Exception as e:
            logger.error(f"[BM25 Refresh Failed] error={e}")
            
        from knowledge_service.config.embedding import embedding_settings
        
        update_progress("Ingestion complete!", 100)
        
        # Calculate size estimate (very rough based on len of strings + vectors)
        estimated_kb = (len(raw_content) + (len(embeddings_res) * 768 * 4)) / 1024 if embeddings_res else len(raw_content) / 1024
        
        result = {
            "id": str(knowledge_doc.knowledge_id),
            "chunking_pipeline": decision_trace.chunking_pipeline,
            "chunks_created": len(raw_chunks),
            "embedding_count": len(embeddings_res) if 'embeddings_res' in locals() else 0,
            "embedding_model": embedding_settings.model_name,
            "estimated_size_kb": round(estimated_kb, 2),
            "latency": round((time.time() - start_time) * 1000)
        }
        
        if task_id and task_id in task_tracker:
            task_tracker[task_id]["result"] = result
            
        return result
