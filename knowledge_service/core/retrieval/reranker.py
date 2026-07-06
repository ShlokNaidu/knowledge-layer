import time
from typing import List, Optional
from knowledge_service.domain.models.search import SearchResult, QueryContext
from knowledge_service.core.models.model_manager import LocalModelManager

class CrossEncoderReranker:
    """
    Reranks a pruned candidate pool using a real Cross-Encoder model.
    Fetches the model instance from LocalModelManager.
    """
    def __init__(self):
        # Intentionally empty: LocalModelManager provides the CrossEncoder model
        # on-demand via get_reranker_model(). No instance state is required at
        # construction time. This is the established lazy-init pattern for
        # CPU-bound models in this service.
        ...

    async def rerank(self, context: QueryContext, candidates: List[SearchResult], top_k: Optional[int] = None) -> List[SearchResult]:
        if not candidates:
            return []
            
        start = time.perf_counter()
        
        manager = LocalModelManager()
        model = await manager.get_reranker_model()
        
        # Prepare pairs: [query, chunk_text]
        pairs = [[context.semantic_query, res.chunk.chunk_text] for res in candidates]
        
        # Predict scores
        scores = model.predict(pairs)
        
        for idx, res in enumerate(candidates):
            # Sigmoid could be applied to normalize, but raw scores work for sorting
            res.reranker_score = float(scores[idx])
            
        # Re-sort descending
        candidates.sort(key=lambda x: x.reranker_score, reverse=True)
        
        if top_k is not None:
            candidates = candidates[:top_k]
            
        for idx, res in enumerate(candidates):
            res.ranking_position = idx + 1
            
        return candidates
