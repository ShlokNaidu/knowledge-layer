from typing import List, Dict
from uuid import UUID
import time
from knowledge_service.domain.interfaces.retrieval import BaseRetriever
from knowledge_service.domain.models.search import QueryContext, SearchResult
from knowledge_service.domain.models.enums import RetrievalStrategy
from .dense import DenseRetriever
from .sparse import SparseRetriever

class HybridRetriever(BaseRetriever):
    """
    Executes both Dense and Sparse retrieval and merges using Reciprocal Rank Fusion (RRF).
    """
    def __init__(self, dense: DenseRetriever, sparse: SparseRetriever):
        self.dense = dense
        self.sparse = sparse
        self.rrf_k = 60

    async def retrieve(self, context: QueryContext) -> List[SearchResult]:
        start = time.perf_counter()
        
        # In a real implementation these would run concurrently with asyncio.gather
        dense_results = await self.dense.retrieve(context)
        sparse_results = await self.sparse.retrieve(context)
        
        # RRF Merge
        scores: Dict[UUID, float] = {}
        merged: Dict[UUID, SearchResult] = {}
        
        def apply_rrf(results: List[SearchResult]):
            for rank, res in enumerate(results):
                cid = res.chunk_id
                if cid not in scores:
                    scores[cid] = 0.0
                scores[cid] += 1.0 / (self.rrf_k + rank + 1)
                
        apply_rrf(dense_results)
        apply_rrf(sparse_results)
        
        for r in dense_results:
            cid = r.chunk_id
            if cid not in merged:
                merged[cid] = r
                
        for r in sparse_results:
            cid = r.chunk_id
            if cid not in merged:
                merged[cid] = r
                
        final_results = []
        for cid, score in scores.items():
            result = merged[cid]
            result.similarity_score = score
            result.retrieval_strategy = RetrievalStrategy.HYBRID
            final_results.append(result)
            
        final_results.sort(key=lambda x: x.similarity_score, reverse=True)
        
        # apply limit
        final_results = final_results[:context.limit]
        
        for idx, res in enumerate(final_results):
            res.ranking_position = idx + 1
            res.latency_ms = (time.perf_counter() - start) * 1000
            
        return final_results
