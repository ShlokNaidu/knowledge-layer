from abc import ABC, abstractmethod
from typing import TypeVar, Generic, List, Optional
from uuid import UUID
from knowledge_service.domain.models.document import KnowledgeDocument
from knowledge_service.domain.models.chunk import Chunk, Embedding
from knowledge_service.domain.models.relationship import KnowledgeLink

ModelType = TypeVar("ModelType")

class BaseRepository(Generic[ModelType], ABC):
    @abstractmethod
    async def get(self, id: UUID) -> Optional[ModelType]:
        pass
        
    @abstractmethod
    async def bulk_insert(self, objs: List[ModelType]) -> None:
        pass
        
    @abstractmethod
    async def bulk_update(self, objs: List[ModelType]) -> None:
        pass
        
    @abstractmethod
    async def bulk_delete(self, ids: List[UUID]) -> None:
        pass
        
    @abstractmethod
    async def count(self) -> int:
        pass

class DocumentRepository(BaseRepository[KnowledgeDocument]):
    @abstractmethod
    async def delete_document_cascade(self, document_id: UUID) -> None:
        pass

class ChunkRepository(BaseRepository[Chunk]):
    @abstractmethod
    async def get_by_document(self, document_id: UUID) -> List[Chunk]:
        pass

class EmbeddingRepository(BaseRepository[Embedding]):
    @abstractmethod
    async def get_by_chunk(self, chunk_id: UUID) -> Optional[Embedding]:
        pass

class KnowledgeRelationshipRepository(BaseRepository[KnowledgeLink]):
    @abstractmethod
    async def get_by_source(self, source_id: UUID) -> List[KnowledgeLink]:
        pass
    
    @abstractmethod
    async def get_by_target(self, target_id: UUID) -> List[KnowledgeLink]:
        pass
