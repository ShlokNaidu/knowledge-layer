from abc import ABC, abstractmethod
from typing import List, Dict, Any, Tuple
from uuid import UUID
from knowledge_service.domain.models.chunk import Chunk

class ScoredChunk:
    def __init__(self, chunk: Chunk, score: float):
        self.chunk = chunk
        self.score = score

class VectorStoreInterface(ABC):
    @abstractmethod
    async def insert_vector(self, chunk_id: UUID, embedding: List[float], metadata: Dict[str, Any]) -> None:
        pass
        
    @abstractmethod
    async def insert_vectors(self, vectors: List[Dict[str, Any]]) -> None:
        pass
        
    @abstractmethod
    async def delete_vector(self, chunk_id: UUID) -> None:
        pass
        
    @abstractmethod
    async def delete_vectors(self, chunk_ids: List[UUID]) -> None:
        pass
        
    @abstractmethod
    async def similarity_search(self, query_vector: List[float], top_k: int) -> List[ScoredChunk]:
        pass
        
    @abstractmethod
    async def batch_similarity_search(self, query_vectors: List[List[float]], top_k: int) -> List[List[ScoredChunk]]:
        pass
        
    @abstractmethod
    async def update_embedding(self, chunk_id: UUID, embedding: List[float]) -> None:
        pass
        
    @abstractmethod
    async def reindex_document(self, document_id: UUID, new_vectors: List[Dict[str, Any]]) -> None:
        pass
