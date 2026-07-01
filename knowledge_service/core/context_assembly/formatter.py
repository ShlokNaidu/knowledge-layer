from typing import List
from knowledge_service.domain.models.search import SearchResult

class PromptFormatter:
    """
    Formats budgeted SearchResults into a deterministic Markdown string for LLM consumption.
    """
    def format(self, results: List[SearchResult]) -> str:
        formatted_chunks = []
        for idx, res in enumerate(results):
            # Include citation/reference headers
            header = f"### [Source {idx+1}] Document: {res.originating_document.title or res.document_id}"
            
            content = res.chunk.chunk_text
            formatted_chunks.append(f"{header}\n{content}\n")
            
        return "\n---\n".join(formatted_chunks)
