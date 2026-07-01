from typing import Dict, Any, List
from knowledge_service.core.retrieval.parser import QueryParser
from knowledge_service.core.retrieval.factory import RetrievalFactory
from knowledge_service.core.retrieval.dedup import Deduplicator
from knowledge_service.core.retrieval.reranker import CrossEncoderReranker
from knowledge_service.core.context_assembly.expander import RelationshipExpander
from knowledge_service.core.context_assembly.assembler import ContextAssembler
from knowledge_service.core.context_assembly.budget import ContextBudgetManager
from knowledge_service.core.context_assembly.formatter import PromptFormatter
from knowledge_service.domain.interfaces.repositories import KnowledgeRelationshipRepository, DocumentRepository
from knowledge_service.infrastructure.embeddings.sentence_transformer_provider import SentenceTransformerEmbeddingProvider
import time
import uuid
import logging
from pydantic import BaseModel
from knowledge_service.domain.models.search import SearchRequest

logger = logging.getLogger(__name__)

class RetrievalResult(BaseModel):
    assembled_prompt: str
    metadata: Dict[str, Any]

class RetrievalService:
    """
    Orchestrates the entire retrieval pipeline. No business logic exists here.
    """
    def __init__(
        self,
        uow,
        embedding_provider: SentenceTransformerEmbeddingProvider = None
    ):
        self.uow = uow
        self.parser = QueryParser()
        self.factory = RetrievalFactory()
        self.dedup = Deduplicator()
        self.reranker = CrossEncoderReranker()
        self.assembler = ContextAssembler()
        self.budget_manager = ContextBudgetManager(max_tokens=8000)
        self.formatter = PromptFormatter()
        self.embedding_provider = embedding_provider or SentenceTransformerEmbeddingProvider()
        
    async def retrieve(self, request: SearchRequest) -> RetrievalResult:
        execution_id = getattr(request, "request_id", None) or str(uuid.uuid4())
        start_time = time.perf_counter()
        logger.info(f"[Retrieval Start] execution_id={execution_id}")
        
        # 1. Parse Query & Extract Metadata Filters
        context = self.parser.parse(request.model_dump())
        
        # 2. Query Embedding Generation (Exactly Once per request)
        embed_res = await self.embedding_provider.embed(context.semantic_query)
        context.query_embedding = embed_res.embedding
        
        # 2. Retrieval Strategy
        stage_start = time.perf_counter()
        retriever = self.factory.get_retriever(context.strategy)
        results = await retriever.retrieve(context)
        logger.info(f"[Base Retrieval Complete] execution_id={execution_id} latency_ms={(time.perf_counter()-stage_start)*1000:.2f}")
        
        # 3. Deduplication
        results = self.dedup.deduplicate(results)
        
        # 4. Reranking (Cross Encoder)
        stage_start = time.perf_counter()
        results = await self.reranker.rerank(context, results)
        logger.info(f"[Reranking Complete] execution_id={execution_id} latency_ms={(time.perf_counter()-stage_start)*1000:.2f}")
        
        # 5. Relationship Expansion
        stage_start = time.perf_counter()
        async with self.uow:
            expander = RelationshipExpander(self.uow.relationships, self.uow.documents)
            results = await expander.expand(results)
        logger.info(f"[Relationship Expansion Complete] execution_id={execution_id} latency_ms={(time.perf_counter()-stage_start)*1000:.2f}")
        
        # 6. Context Assembly
        assembled_results = self.assembler.assemble(results)
        
        # 7. Context Budget Manager
        budgeted_results = self.budget_manager.trim(assembled_results)
        
        # 8. Prompt Formatting
        final_prompt = self.formatter.format(budgeted_results)
        
        total_latency = (time.perf_counter() - start_time) * 1000
        
        return RetrievalResult(
            assembled_prompt=final_prompt,
            metadata={
                "strategy": context.strategy,
                "latency_ms": total_latency,
                "num_chunks": len(budgeted_results)
            }
        )
