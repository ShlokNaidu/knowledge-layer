from abc import ABC, abstractmethod
from knowledge_service.domain.interfaces.repositories import (
    DocumentRepository,
    ChunkRepository,
    EmbeddingRepository,
    KnowledgeRelationshipRepository
)

class UnitOfWork(ABC):
    documents: DocumentRepository
    chunks: ChunkRepository
    embeddings: EmbeddingRepository
    relationships: KnowledgeRelationshipRepository

    @abstractmethod
    async def __aenter__(self) -> "UnitOfWork":
        pass

    @abstractmethod
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass

    @abstractmethod
    async def commit(self):
        pass

    @abstractmethod
    async def rollback(self):
        pass
