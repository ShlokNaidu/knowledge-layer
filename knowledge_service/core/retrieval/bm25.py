from rank_bm25 import BM25Okapi
import asyncio
from typing import List, Dict, Any, Optional
from uuid import UUID
from knowledge_service.infrastructure.database.session import async_session_maker
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork

class BM25IndexManager:
    """
    Singleton manager for the in-memory BM25 index.
    Follows strict lifecycle: Load on startup -> Mark dirty on ingest -> Background rebuild.
    """
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(BM25IndexManager, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
        
    def __init__(self):
        if self._initialized:
            return
        self.bm25: Optional[BM25Okapi] = None
        self.corpus_chunks: List[Dict[str, Any]] = []
        self.is_dirty = False
        self._lock = asyncio.Lock()
        self._initialized = True
        self.uow = SQLAlchemyUnitOfWork(async_session_maker)
        
    def _tokenize(self, text: str) -> List[str]:
        # Simple tokenization for MVP. 
        return text.lower().split()
        
    async def build_index(self):
        """Loads all chunks and builds the index. Used on startup or reindex."""
        async with self._lock:
            async with self.uow:
                # Fetch all chunks and their document metadata for filtering
                # In production, this might be paginated. MVP assumes it fits in memory.
                docs = await self.uow.documents.list(0, 100000)
                doc_map = {d.knowledge_id: d for d in docs}
                
                chunks = await self.uow.chunks.list(0, 500000)
                
                self.corpus_chunks = []
                tokenized_corpus = []
                
                for c in chunks:
                    d = doc_map.get(c.document_id)
                    if not d: continue
                    
                    self.corpus_chunks.append({
                        "chunk": c,
                        "document": d
                    })
                    tokenized_corpus.append(self._tokenize(c.chunk_text))
                    
                if tokenized_corpus:
                    self.bm25 = BM25Okapi(tokenized_corpus)
                self.is_dirty = False

    async def mark_dirty_and_rebuild(self):
        """Called upon ingestion. Marks dirty and triggers background rebuild."""
        self.is_dirty = True
        asyncio.create_task(self.build_index())
        
    def search(self, query: str, top_k: int, filters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Searches current valid index."""
        if not self.bm25 or not self.corpus_chunks:
            return []
            
        tokenized_query = self._tokenize(query)
        scores = self.bm25.get_scores(tokenized_query)
        
        # Zip scores with chunks and apply filters
        scored_items = []
        for idx, score in enumerate(scores):
            if score <= 0: continue
            
            item = self.corpus_chunks[idx]
            doc = item["document"]
            
            # Apply filters
            if filters:
                if filters.get("user_id") and doc.metadata.get("user_id") != str(filters["user_id"]):
                    continue
                if filters.get("source_agent") and doc.source_agent_id != filters["source_agent"]:
                    continue
                    
            scored_items.append({
                "chunk": item["chunk"],
                "document": doc,
                "score": score
            })
            
        # Sort and return top_k
        scored_items.sort(key=lambda x: x["score"], reverse=True)
        top_items = scored_items[:top_k]
        
        # Normalize scores to [0, 1] range using max-score normalization
        # so they are comparable with the dense retriever's cosine similarity scores
        if top_items:
            max_score = top_items[0]["score"]
            if max_score > 0:
                for item in top_items:
                    item["score"] = item["score"] / max_score
                    
        return top_items
