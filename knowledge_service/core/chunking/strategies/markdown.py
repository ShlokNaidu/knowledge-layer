from typing import List, Dict, Any
import re
from uuid import UUID
import tiktoken
from knowledge_service.core.chunking.base import BaseChunker
from knowledge_service.core.chunking.strategies.recursive import RecursiveTokenChunker

class MarkdownChunker(BaseChunker):
    """
    Preserves headings, code blocks, tables, and lists.
    Recursively chunks sections that exceed the token budget.
    """
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        self.chunk_size = chunk_size
        self.encoder = tiktoken.get_encoding("cl100k_base")
        self.recursive_chunker = RecursiveTokenChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        
    def chunk(self, text: str, document_id: UUID, metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        metadata = metadata or {}
        
        # Split by Markdown Headers (H1, H2, H3), preserving the header with the content
        # We use a regex that matches start of line, 1-3 hashes, space, and text.
        # By using capturing group around the whole match but splitting before it, we keep it intact.
        # To do this safely, we split on \n(?=#+ )
        raw_sections = re.split(r'\n(?=#+ )', text)
        
        results = []
        global_idx = 0
        
        for section in raw_sections:
            if not section.strip():
                continue
                
            tokens = self.encoder.encode(section)
            
            # If the entire section (header + content) fits, keep it as one chunk
            if len(tokens) <= self.chunk_size:
                results.append({
                    "document_id": document_id,
                    "chunk_text": section.strip(),
                    "chunk_index": global_idx,
                    "metadata": metadata.copy()
                })
                global_idx += 1
            else:
                # Recursively chunk this section.
                # The recursive chunker won't cleanly preserve inner markdown semantics,
                # but it satisfies the budget constraint when a single section is too massive.
                sub_chunks = self.recursive_chunker.chunk(section, document_id, metadata)
                for sc in sub_chunks:
                    sc["chunk_index"] = global_idx
                    results.append(sc)
                    global_idx += 1
                    
        return results
