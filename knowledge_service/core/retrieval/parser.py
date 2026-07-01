from typing import Dict, Any
from knowledge_service.domain.models.search import QueryContext, QueryFilters
from knowledge_service.domain.models.enums import RetrievalStrategy
from .rewriter import QueryRewriter

class QueryParser:
    def __init__(self):
        self.rewriter = QueryRewriter()
        
    def parse(self, raw_payload: Dict[str, Any]) -> QueryContext:
        """
        Extracts semantic query and metadata filters from a raw API payload.
        The retrieval layer NEVER receives raw user text directly.
        """
        raw_query = raw_payload.get("query", "")
        semantic_query = self.rewriter.rewrite(raw_query)
        
        # Extract filters
        raw_filters = raw_payload.get("filters", {})
        filters = QueryFilters(
            user_id=raw_filters.get("user_id"),
            chat_id=raw_filters.get("chat_id"),
            execution_id=raw_filters.get("execution_id"),
            request_id=raw_filters.get("request_id"),
            source_agent=raw_filters.get("source_agent"),
            document_type=raw_filters.get("document_type"),
            language=raw_filters.get("language"),
            framework=raw_filters.get("framework"),
            tags=raw_filters.get("tags", []),
            created_after=raw_filters.get("created_after"),
            created_before=raw_filters.get("created_before")
        )
        
        # Extract strategy and limit
        strategy_str = raw_payload.get("strategy")
        strategy = RetrievalStrategy(strategy_str) if strategy_str else RetrievalStrategy.HYBRID
        limit = raw_payload.get("limit", 10)
        
        return QueryContext(
            raw_query=raw_query,
            semantic_query=semantic_query,
            filters=filters,
            limit=limit,
            strategy=strategy
        )
