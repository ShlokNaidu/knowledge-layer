from sqlalchemy.ext.asyncio import AsyncSession
from knowledge_service.domain.interfaces.uow import UnitOfWork
from knowledge_service.infrastructure.repositories.document import SQLAlchemyDocumentRepository
from knowledge_service.infrastructure.repositories.chunk import SQLAlchemyChunkRepository
from knowledge_service.infrastructure.repositories.embedding import SQLAlchemyEmbeddingRepository
from knowledge_service.infrastructure.repositories.relationship import SQLAlchemyRelationshipRepository

class SQLAlchemyUnitOfWork(UnitOfWork):
    def __init__(self, session_factory):
        self.session_factory = session_factory
        self.session: AsyncSession = None

    async def __aenter__(self):
        self.session = self.session_factory()
        self.documents = SQLAlchemyDocumentRepository(self.session)
        self.chunks = SQLAlchemyChunkRepository(self.session)
        self.embeddings = SQLAlchemyEmbeddingRepository(self.session)
        self.relationships = SQLAlchemyRelationshipRepository(self.session)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            await self.rollback()
        else:
            await self.commit()
        await self.session.close()

    async def commit(self):
        await self.session.commit()

    async def rollback(self):
        await self.session.rollback()
