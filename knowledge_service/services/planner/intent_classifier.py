class IntentClassifier:
    """
    Determines the intent of a given user query using deterministic heuristics.
    Future: Can be replaced or augmented with an LLM-based classifier.
    """
    
    INTENT_MAP = {
        "summary": ["summarize", "summary", "tl;dr", "tldr"],
        "comparison": ["compare", "difference between", "vs", "versus"],
        "table_lookup": ["table", "column", "row", "data from"],
        "timeline": ["timeline", "when", "dates", "chronological"],
        "keyword_search": ["find information about", "search for"],
        "fact_lookup": ["specific fact"],
        "document_overview": ["overview"],
        "section_lookup": ["look up this section"]
    }
    
    def classify(self, query: str) -> str:
        query_lower = query.lower()
        
        for intent, keywords in self.INTENT_MAP.items():
            if any(kw in query_lower for kw in keywords):
                return intent.upper()
                
        return "GENERAL_QA"
