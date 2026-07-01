from abc import ABC, abstractmethod
from typing import List
from knowledge_service.domain.models.search import QueryContext, SearchResult

class BaseRetriever(ABC):
    @abstractmethod
    async def retrieve(self, context: QueryContext) -> List[SearchResult]:
        """
        Executes a retrieval strategy based on the QueryContext.
        Must return strongly-typed SearchResult objects.
        """
        pass
