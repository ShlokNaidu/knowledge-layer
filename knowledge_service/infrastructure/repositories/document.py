from uuid import UUID
from sqlalchemy import delete
from knowledge_service.infrastructure.repositories.base import SQLAlchemyBaseRepository
from knowledge_service.domain.interfaces.repositories import DocumentRepository
from knowledge_service.domain.models.document import Document
from knowledge_service.infrastructure.database.models.document import DBDocument

class SQLAlchemyDocumentRepository(SQLAlchemyBaseRepository[Document, DBDocument], DocumentRepository):
    def __init__(self, session):
        super().__init__(session, Document, DBDocument)

    async def delete_document_cascade(self, document_id: UUID) -> None:
        stmt = delete(DBDocument).where(DBDocument.id == document_id)
        # Because foreign keys are set to ON DELETE CASCADE for chunks/embeddings,
        # deleting the document here will automatically cascade down.
        await self.session.execute(stmt)
