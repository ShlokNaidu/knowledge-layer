from typing import List, Dict, Any
import tiktoken
from uuid import UUID
from knowledge_service.core.chunking.base import BaseChunker

class RecursiveTokenChunker(BaseChunker):
    """
    Recursively splits text to fit within a given token limit.
    Preserves sentence boundaries as much as possible.
    """
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50, model_name: str = "cl100k_base"):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.encoder = tiktoken.get_encoding(model_name)
        # Ordered separators to try: double newline, newline, space, char
        self.separators = ["\n\n", "\n", " ", ""]

    def _split_text(self, text: str, separators: List[str]) -> List[str]:
        final_chunks = []
        if not text:
            return final_chunks
            
        # If the text fits in the budget, return it
        tokens = self.encoder.encode(text)
        if len(tokens) <= self.chunk_size:
            return [text]
            
        # Find the highest priority separator that actually exists in the text
        separator = separators[-1]
        new_separators = []
        for i, s in enumerate(separators):
            if s == "" or s in text:
                separator = s
                new_separators = separators[i+1:]
                break

        # Split text by chosen separator
        splits = text.split(separator) if separator != "" else list(text)
        
        # Merge splits iteratively
        current_chunk = []
        current_length = 0
        
        for split in splits:
            if not split: continue
            
            split_tokens = self.encoder.encode(split)
            split_len = len(split_tokens)
            
            # If the single split is larger than our chunk size, recurse on it
            if split_len > self.chunk_size:
                if current_chunk:
                    chunk_text = separator.join(current_chunk)
                    if chunk_text.strip(): final_chunks.append(chunk_text)
                    current_chunk = []
                    current_length = 0
                    
                sub_chunks = self._split_text(split, new_separators)
                final_chunks.extend(sub_chunks)
                continue
                
            # If adding this split exceeds size, flush the current chunk
            if current_length + split_len > self.chunk_size and current_length > 0:
                chunk_text = separator.join(current_chunk)
                if chunk_text.strip(): final_chunks.append(chunk_text)
                
                # Backtrack to satisfy overlap
                overlap_len = 0
                overlap_chunk = []
                for item in reversed(current_chunk):
                    item_len = len(self.encoder.encode(item))
                    if overlap_len + item_len <= self.chunk_overlap:
                        overlap_chunk.insert(0, item)
                        overlap_len += item_len
                    else:
                        break
                        
                current_chunk = overlap_chunk
                current_length = overlap_len
                
            current_chunk.append(split)
            current_length += split_len
            
        if current_chunk:
            chunk_text = separator.join(current_chunk)
            if chunk_text.strip(): final_chunks.append(chunk_text)
            
        return final_chunks

    def chunk(self, text: str, document_id: UUID, metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        metadata = metadata or {}
        raw_chunks = self._split_text(text, self.separators)
        
        results = []
        for i, chunk_text in enumerate(raw_chunks):
            results.append({
                "document_id": document_id,
                "chunk_text": chunk_text.strip(),
                "chunk_index": i,
                "metadata": metadata.copy()
            })
            
        return results
