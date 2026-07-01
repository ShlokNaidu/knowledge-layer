from typing import List
from knowledge_service.domain.models.search import SearchResult

class ContextBudgetManager:
    """
    Safely trims overflow from context to guarantee LLM context window safety.
    """
    def __init__(self, max_tokens: int = 16000):
        self.max_tokens = max_tokens
        
    def _estimate_tokens(self, text: str) -> int:
        # Simple heuristic: ~4 chars per token
        return len(text) // 4
        
    def trim(self, assembled_results: List[SearchResult]) -> List[SearchResult]:
        current_tokens = 0
        budgeted = []
        
        for res in assembled_results:
            tokens = self._estimate_tokens(res.chunk.chunk_text)
            if current_tokens + tokens <= self.max_tokens:
                budgeted.append(res)
                current_tokens += tokens
            else:
                # Budget exhausted
                break
                
        return budgeted
