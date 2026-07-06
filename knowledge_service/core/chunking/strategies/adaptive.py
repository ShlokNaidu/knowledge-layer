from typing import List, Dict, Any
from uuid import UUID
from knowledge_service.core.chunking.base import BaseChunker
from knowledge_service.core.chunking.strategies.recursive import RecursiveTokenChunker
from knowledge_service.core.chunking.strategies.sliding_window import SlidingWindowChunker

class AdaptiveChunker(BaseChunker):
    """
    Reads the document metadata (injected trace metrics) to dynamically scale
    chunk sizes, overlaps, and boundary sensitivity.
    """
    def chunk(self, text: str, document_id: UUID, metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        metadata = metadata or {}
        
        # Pull adaptive signals from metadata if injected by analysis engine
        # e.g., metadata.get("document_entropy", 0.5)
        # Default fallback values
        entropy = metadata.get("document_entropy", 0.5)
        cohesion = metadata.get("estimated_semantic_cohesion", 0.5)
        
        # High entropy (dense information like logs/code) -> smaller chunks
        # High cohesion (prose) -> larger chunks
        
        base_size = 500
        base_overlap = 50
        
        # Scale between 200 and 1000 tokens
        target_size = int(base_size * (cohesion * 1.5) / max(0.1, entropy))
        target_size = max(200, min(1000, target_size))
        
        # Overlap scales with entropy (denser text needs more overlap context)
        target_overlap = int(base_overlap * max(1.0, entropy * 2))
        target_overlap = max(50, min(300, target_overlap))
        
        # We can delegate to recursive or sliding window based on need
        if cohesion > 0.7:
            chunker = SlidingWindowChunker(chunk_size=target_size, overlap=target_overlap)
        else:
            chunker = RecursiveTokenChunker(chunk_size=target_size, chunk_overlap=target_overlap)
            
        return chunker.chunk(text, document_id, metadata)
