import time
from typing import List, Dict, Any
from uuid import UUID
from knowledge_service.domain.models.traces import ChunkingTrace
from knowledge_service.core.chunking.factory import ChunkFactory

class ChunkingPipeline:
    """
    Composes chunkers dynamically based on the Decision Engine's output.
    Executes sequentially: Output of Chunker N is fed into Chunker N+1.
    """
    def __init__(self):
        self.factory = ChunkFactory()
        
    def execute(self, text: str, document_id: UUID, metadata: Dict[str, Any], strategies: List[str]) -> tuple[List[Dict[str, Any]], ChunkingTrace]:
        start_time = time.perf_counter()
        trace = ChunkingTrace(strategies_executed=strategies)
        
        # Initial chunk is just the whole document
        current_chunks = [{"chunk_text": text, "document_id": document_id, "metadata": metadata}]
        
        for strategy_name in strategies:
            # We map strings from the decision trace back to the enum/factory
            # For robustness, we assume the factory has string or enum keys
            try:
                # Need to resolve strategy to enum or pass string if factory supports it
                # For now, assume the factory has a way or we just map it.
                # Assuming factory uses ChunkingStrategy enum.
                from knowledge_service.domain.models.enums import ChunkingStrategy
                strategy_enum = ChunkingStrategy[strategy_name.upper()]
                chunker = self.factory.get_chunker(strategy_enum)
            except KeyError:
                # Fallback to recursive if strategy not found
                chunker = self.factory.get_chunker(ChunkingStrategy.RECURSIVE)
                
            next_chunks = []
            for chunk in current_chunks:
                # A chunker usually takes text, document_id, metadata
                # The factory chunkers return list of dicts.
                result_chunks = chunker.chunk(chunk["chunk_text"], document_id, chunk["metadata"])
                next_chunks.extend(result_chunks)
            current_chunks = next_chunks
            
        # Re-index globally after full pipeline executes
        filename = metadata.get("filename", "Unknown Document")
        for i, c in enumerate(current_chunks):
            c["chunk_index"] = i
            # Inject context header so isolated chunks retain global meaning
            if not c["chunk_text"].startswith("File:"):
                c["chunk_text"] = f"File: {filename}\n\n{c['chunk_text']}"
            
        trace.chunks_created = len(current_chunks)
        trace.metrics.latency_ms = (time.perf_counter() - start_time) * 1000
        trace.metrics.chunks_processed = len(current_chunks)
        
        return current_chunks, trace
