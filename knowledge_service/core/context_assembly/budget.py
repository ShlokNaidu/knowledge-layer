from typing import List
from knowledge_service.domain.models.search import SearchResult

import tiktoken

class ContextBudgetManager:
    """
    Safely trims overflow from context to guarantee LLM context window safety.
    """
    def __init__(self, max_tokens: int = 16000):
        self.max_tokens = max_tokens
        self.encoder = tiktoken.get_encoding("cl100k_base")
        
    def _estimate_tokens(self, text: str) -> int:
        return len(self.encoder.encode(text))
        
    def trim(self, assembled_results: List[SearchResult], max_tokens: int = None) -> List[SearchResult]:
        effective_budget = max_tokens if max_tokens is not None else self.max_tokens
        current_tokens = 0
        budgeted = []
        
        for res in assembled_results:
            tokens = self._estimate_tokens(res.chunk.chunk_text)
            if current_tokens + tokens <= effective_budget:
                budgeted.append(res)
                current_tokens += tokens
            else:
                # Budget exhausted
                break
                
        return budgeted
