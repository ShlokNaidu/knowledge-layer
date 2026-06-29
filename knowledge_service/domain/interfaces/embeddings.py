from abc import ABC, abstractmethod
from typing import List
from pydantic import BaseModel

class EmbeddingResult(BaseModel):
    embedding: List[float]
    model_version: str
    dimensions: int
    tokens_used: int

class BaseEmbeddingProvider(ABC):
    @abstractmethod
    async def embed(self, text: str) -> EmbeddingResult:
        pass
        
    @abstractmethod
    async def embed_many(self, texts: List[str]) -> List[EmbeddingResult]:
        pass
