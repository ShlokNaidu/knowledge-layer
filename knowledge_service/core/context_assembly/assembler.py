from typing import List
from knowledge_service.domain.models.search import SearchResult

class ContextAssembler:
    """
    Merges retrieval results, preserves logical ordering, and prepares them for the budget manager.
    """
    def assemble(self, results: List[SearchResult]) -> List[SearchResult]:
        # Sort by originating document, then by chunk index to preserve logical ordering
        # where multiple chunks from the same document were retrieved.
        # Fallback to reranker score if chunk_index is the same or 0
        sorted_results = sorted(
            results,
            key=lambda x: (str(x.document_id), x.chunk.chunk_index, -(x.reranker_score or 0.0))
        )
        return sorted_results
