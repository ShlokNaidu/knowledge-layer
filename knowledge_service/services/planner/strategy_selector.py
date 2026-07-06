from knowledge_service.domain.models.enums import RetrievalStrategy

class StrategySelector:
    """
    Selects the optimal retrieval strategy based on the intent.
    """
    def select(self, intent: str) -> RetrievalStrategy:
        if intent in ["KEYWORD_SEARCH"]:
            return RetrievalStrategy.SPARSE
        elif intent in ["FACT_LOOKUP", "SECTION_LOOKUP"]:
            return RetrievalStrategy.DENSE
        elif intent in ["TABLE_LOOKUP", "TIMELINE", "COMPARISON", "DOCUMENT_OVERVIEW"]:
            # Exact matches matter more
            return RetrievalStrategy.HYBRID
        elif intent in ["SUMMARY"]:
            # Semantic understanding is key
            return RetrievalStrategy.HYBRID
        
        # Default to Hybrid for General QA
        return RetrievalStrategy.HYBRID
