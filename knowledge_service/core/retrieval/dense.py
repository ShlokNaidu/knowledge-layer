from typing import List, Optional
import uuid
from knowledge_service.domain.models.search import SearchResult, QueryContext
from knowledge_service.domain.models.chunk import Chunk
from knowledge_service.domain.models.document import KnowledgeDocument
from knowledge_service.domain.models.enums import RetrievalStrategy
from knowledge_service.domain.interfaces.retrieval import BaseRetriever
from knowledge_service.infrastructure.vector_store.pgvector_store import PgVectorStore
from knowledge_service.infrastructure.database.session import async_session_maker
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
import time

class DenseRetriever(BaseRetriever):
    """
    Executes actual dense vector similarity search against pgvector.
    Uses cached query_embedding from QueryContext.
    """
    def __init__(self):
        self.vector_store = PgVectorStore(async_session_maker)
        self.uow = SQLAlchemyUnitOfWork(async_session_maker)
        
    async def retrieve(self, context: QueryContext) -> List[SearchResult]:
        start = time.perf_counter()
        
        if not context.query_embedding:
            return []
            
        filters = context.filters.model_dump(exclude_none=True)
        
        scored_chunks = await self.vector_store.similarity_search(
            query_vector=context.query_embedding,
            top_k=context.limit,
            filters=filters
        )
        
        results = []
        async with self.uow:
            # We need to fetch originating documents to construct valid SearchResults
            for idx, sc in enumerate(scored_chunks):
                doc = await self.uow.documents.get(sc.chunk.document_id)
                if doc:
                    results.append(SearchResult(
                        chunk_id=sc.chunk.id,
                        document_id=sc.chunk.document_id,
                        knowledge_id=doc.knowledge_id,
                        chunk=sc.chunk,
                        originating_document=doc,
                        similarity_score=sc.score,
                        retrieval_strategy=RetrievalStrategy.DENSE,
                        latency_ms=(time.perf_counter() - start) * 1000,
                        ranking_position=idx + 1
                    ))
                    
        return results
