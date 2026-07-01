from typing import List
import time
from knowledge_service.domain.interfaces.retrieval import BaseRetriever
from knowledge_service.domain.models.search import QueryContext, SearchResult
from knowledge_service.domain.models.document import KnowledgeDocument
from knowledge_service.domain.models.enums import RetrievalStrategy
from knowledge_service.core.retrieval.bm25 import BM25IndexManager

class SparseRetriever(BaseRetriever):
    """
    Retrieves chunks using BM25 keyword matching from the in-memory index.
    """
    def __init__(self):
        self.bm25_manager = BM25IndexManager()
        
    async def retrieve(self, context: QueryContext) -> List[SearchResult]:
        start = time.perf_counter()
        
        filters = context.filters.model_dump(exclude_none=True)
        scored_items = self.bm25_manager.search(
            query=context.semantic_query,
            top_k=context.limit,
            filters=filters
        )
        
        results = []
        for idx, item in enumerate(scored_items):
            doc = item["document"]
            
            results.append(SearchResult(
                chunk_id=item["chunk"].id,
                document_id=item["chunk"].document_id,
                knowledge_id=doc.knowledge_id,
                chunk=item["chunk"],
                originating_document=doc,
                similarity_score=item["score"],
                retrieval_strategy=RetrievalStrategy.SPARSE,
                latency_ms=(time.perf_counter() - start) * 1000,
                ranking_position=idx + 1
            ))
            
        return results
