from typing import List, Dict, Any
from uuid import UUID
import tiktoken
from knowledge_service.core.chunking.base import BaseChunker

class SlidingWindowChunker(BaseChunker):
    """
    Overlapping chunker ensuring deep context preservation across boundaries.
    Useful for continuous prose or unstructured text where boundaries are weak.
    """
    def __init__(self, chunk_size: int = 400, overlap: int = 100):
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.encoder = tiktoken.get_encoding("cl100k_base")

    def chunk(self, text: str, document_id: UUID, metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        metadata = metadata or {}
        tokens = self.encoder.encode(text)
        
        if len(tokens) <= self.chunk_size:
            return [{"document_id": document_id, "chunk_text": text, "metadata": metadata.copy()}]
            
        chunks = []
        start = 0
        while start < len(tokens):
            end = min(start + self.chunk_size, len(tokens))
            chunk_tokens = tokens[start:end]
            chunk_text = self.encoder.decode(chunk_tokens)
            chunks.append({
                "document_id": document_id,
                "chunk_text": chunk_text,
                "metadata": metadata.copy()
            })
            start += self.chunk_size - self.overlap
            
        return chunks
