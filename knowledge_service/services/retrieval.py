import uuid
import time
import logging
from typing import Dict, Any, List, Optional
from pydantic import BaseModel

from knowledge_service.domain.models.search import SearchRequest, SearchResult
from knowledge_service.domain.models.planner import Citation, RetrievalPlan
from knowledge_service.core.retrieval.dense import DenseRetriever
from knowledge_service.core.retrieval.sparse import SparseRetriever
from knowledge_service.core.retrieval.pipeline import RetrievalPipeline
from knowledge_service.core.retrieval.parser import QueryParser
from knowledge_service.infrastructure.embeddings.sentence_transformer_provider import SentenceTransformerEmbeddingProvider
from knowledge_service.core.context_assembly.assembler import ContextAssembler
from knowledge_service.core.context_assembly.budget import ContextBudgetManager
from knowledge_service.core.context_assembly.formatter import PromptFormatter
from knowledge_service.core.context_assembly.compressor import ContextCompressor
from knowledge_service.core.context_assembly.expander import RelationshipExpander

logger = logging.getLogger(__name__)

class RetrievalResult(BaseModel):
    assembled_prompt: str
    metadata: Dict[str, Any]
    sources: Optional[List[Citation]] = None
    planner: Optional[RetrievalPlan] = None

class RetrievalService:
    def __init__(self, uow=None):
        self.uow = uow
        self.dense = DenseRetriever()
        self.sparse = SparseRetriever()
        self.pipeline = RetrievalPipeline(self.dense, self.sparse)
        
        self.parser = QueryParser()
        self.embedding_provider = SentenceTransformerEmbeddingProvider()
        
        self.assembler = ContextAssembler()
        self.compressor = ContextCompressor()
        self.budget_manager = ContextBudgetManager()
        self.formatter = PromptFormatter()

    async def retrieve(self, request: SearchRequest) -> RetrievalResult:
        start_time = time.time()
        logger.info(f"[Retrieval Start] request_id={request.request_id} query='{request.query}'")
        
        # 0. Parse and Embed
        query_context = self.parser.parse(request.model_dump())
        embed_res = await self.embedding_provider.embed(query_context.semantic_query)
        query_context.query_embedding = embed_res.embedding
        
        # 1. Retrieve & Rerank via Pipeline
        decision_trace_dict = request.filters.pop("decision_trace", None)
        stages = decision_trace_dict.get("retrieval_pipeline", ["DENSE", "SPARSE", "DEDUP", "CROSS_ENCODER"]) if decision_trace_dict else ["DENSE", "SPARSE", "DEDUP", "CROSS_ENCODER"]
        
        candidates, retrieval_trace = await self.pipeline.execute(query_context, stages)
        
        # 2. Context Compression
        compression_trace = None
        if "COMPRESS" in stages:
            candidates, compression_trace = self.compressor.compress(request.query, candidates)
            
        # 3. Relationship Expansion
        if self.uow:
            async with self.uow:
                expander = RelationshipExpander(self.uow.relationships, self.uow.documents)
                expanded = await expander.expand(candidates)
        else:
            expanded = candidates
        
        # 4. Context Assembly & Budget
        ordered_chunks = self.assembler.assemble(expanded)
        budgeted_chunks = self.budget_manager.trim(ordered_chunks, max_tokens=4000)
        
        # 5. Format Prompt
        final_prompt = self.formatter.format(budgeted_chunks)
        
        # 6. Build Citations
        citations = []
        for c in budgeted_chunks:
            citations.append(Citation(
                document_id=c.document_id,
                knowledge_id=c.knowledge_id,
                chunk_id=c.chunk_id,
                source_agent=c.originating_document.source_agent if c.originating_document else "UNKNOWN",
                similarity_score=c.similarity_score,
                reranker_score=c.reranker_score,
            ))
            
        logger.info(
            f"[Retrieval Complete] request_id={request.request_id} "
            f"candidates={len(expanded)} budgeted={len(budgeted_chunks)} "
            f"latency_ms={round((time.time() - start_time) * 1000)}"
        )
        
        result_meta = {
            "retrieval_trace": retrieval_trace.model_dump(),
            "decision_trace": decision_trace_dict
        }
        if compression_trace:
            result_meta["compression_trace"] = compression_trace.model_dump()
            
        return RetrievalResult(
            assembled_prompt=final_prompt,
            sources=citations,
            metadata=result_meta
        )
