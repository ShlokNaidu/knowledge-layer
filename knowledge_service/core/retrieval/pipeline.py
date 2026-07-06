import time
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from knowledge_service.domain.models.search import SearchRequest, SearchResult, QueryContext
from knowledge_service.domain.models.traces import RetrievalTrace
from knowledge_service.core.retrieval.dense import DenseRetriever
from knowledge_service.core.retrieval.sparse import SparseRetriever
from knowledge_service.core.retrieval.dedup import Deduplicator
from knowledge_service.core.retrieval.reranker import CrossEncoderReranker
from knowledge_service.config.thresholds import threshold_settings

class RetrievalContext:
    def __init__(self, query_context: QueryContext):
        self.query_context = query_context
        self.candidates: List[SearchResult] = []
        self.sparse_results: List[SearchResult] = []
        self.dense_results: List[SearchResult] = []

class RetrievalPipeline:
    """
    Composes retrieval stages dynamically.
    """
    def __init__(self, dense: DenseRetriever, sparse: SparseRetriever):
        self.dense_retriever = dense
        self.sparse_retriever = sparse
        self.dedup = Deduplicator()
        self.reranker = CrossEncoderReranker()

    async def execute(self, query_context: QueryContext, stages: List[str]) -> tuple[List[SearchResult], RetrievalTrace]:
        start_time = time.perf_counter()
        trace = RetrievalTrace(stages_executed=stages)
        pipeline_context = RetrievalContext(query_context)

        for stage in stages:
            if stage == "FILTER":
                # Filtering is usually baked into dense/sparse via request.filters
                pass
            elif stage == "SPARSE":
                pipeline_context.sparse_results = await self.sparse_retriever.retrieve(query_context)
                # Immediately add to candidates so THRESHOLD/DEDUP work even without explicit MERGE
                pipeline_context.candidates = list(pipeline_context.dense_results) + list(pipeline_context.sparse_results)
            elif stage == "DENSE":
                pipeline_context.dense_results = await self.dense_retriever.retrieve(query_context)
                # Immediately add to candidates so THRESHOLD/DEDUP work even without explicit MERGE
                pipeline_context.candidates = list(pipeline_context.dense_results) + list(pipeline_context.sparse_results)
            elif stage == "MERGE":
                # Explicit merge: combine all collected results
                pipeline_context.candidates = list(pipeline_context.dense_results) + list(pipeline_context.sparse_results)
            elif stage == "DEDUP":
                pipeline_context.candidates = self.dedup.deduplicate(pipeline_context.candidates)
            elif stage == "THRESHOLD":
                # Apply configured similarity threshold
                min_sim = query_context.retrieval_options.get("min_similarity", threshold_settings.min_similarity_score)
                pipeline_context.candidates = [c for c in pipeline_context.candidates if c.similarity_score >= min_sim]
            elif stage == "CROSS_ENCODER":
                if pipeline_context.candidates:
                    pipeline_context.candidates = await self.reranker.rerank(query_context, pipeline_context.candidates, top_k=query_context.limit)
                    # Apply reranker threshold
                    min_reranker = query_context.retrieval_options.get("min_reranker", threshold_settings.min_reranker_score)
                    pipeline_context.candidates = [c for c in pipeline_context.candidates if getattr(c, 'reranker_score', 0) >= min_reranker]

        trace.candidates_found = len(pipeline_context.sparse_results) + len(pipeline_context.dense_results)
        trace.final_results = len(pipeline_context.candidates)
        trace.metrics.latency_ms = (time.perf_counter() - start_time) * 1000
        
        return pipeline_context.candidates, trace
