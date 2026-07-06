from typing import List, Dict, Any
from uuid import UUID
from knowledge_service.core.chunking.base import BaseChunker
from knowledge_service.core.chunking.strategies.recursive import RecursiveTokenChunker
import tiktoken

class TableChunker(BaseChunker):
    """
    Chunks structured tables (e.g. Markdown tables).
    Preserves the header row in every resulting chunk.
    """
    def __init__(self, chunk_size: int = 500):
        self.chunk_size = chunk_size
        self.encoder = tiktoken.get_encoding("cl100k_base")

    def chunk(self, text: str, document_id: UUID, metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        metadata = metadata or {}
        lines = text.strip().split("\n")
        
        # Heuristic: if it looks like a markdown table, the first line is header, second is delimiter
        is_markdown_table = len(lines) >= 2 and "|" in lines[0] and "|" in lines[1] and "-" in lines[1]
        
        results = []
        
        if is_markdown_table:
            header = lines[0] + "\n" + lines[1]
            rows = lines[2:]
            
            current_chunk = [header]
            current_tokens = len(self.encoder.encode(header))
            chunk_idx = 0
            
            for row in rows:
                row_tokens = len(self.encoder.encode(row))
                if current_tokens + row_tokens > self.chunk_size and len(current_chunk) > 1:
                    # Flush
                    results.append({
                        "document_id": document_id,
                        "chunk_text": "\n".join(current_chunk),
                        "chunk_index": chunk_idx,
                        "metadata": metadata.copy()
                    })
                    chunk_idx += 1
                    current_chunk = [header]
                    current_tokens = len(self.encoder.encode(header))
                    
                current_chunk.append(row)
                current_tokens += row_tokens
                
            if len(current_chunk) > 1:
                results.append({
                    "document_id": document_id,
                    "chunk_text": "\n".join(current_chunk),
                    "chunk_index": chunk_idx,
                    "metadata": metadata.copy()
                })
        else:
            # Fallback if not a recognized table format, use recursive chunker
            fallback_chunker = RecursiveTokenChunker(chunk_size=self.chunk_size)
            fallback_chunks = fallback_chunker.chunk(text, document_id, metadata)
            results.extend(fallback_chunks)
            
        return results
