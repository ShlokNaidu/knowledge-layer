from typing import List
from knowledge_service.domain.models.search import SearchResult

class Deduplicator:
    """
    Deduplicates SearchResults before context assembly to prevent wasted tokens.
    """
    def deduplicate(self, results: List[SearchResult]) -> List[SearchResult]:
        seen_chunks = set()
        deduped = []
        for res in results:
            if res.chunk_id not in seen_chunks:
                seen_chunks.add(res.chunk_id)
                deduped.append(res)
        return deduped
