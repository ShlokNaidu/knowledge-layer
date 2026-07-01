from uuid import UUID
from sqlalchemy import delete
from knowledge_service.infrastructure.repositories.base import SQLAlchemyBaseRepository
from knowledge_service.domain.interfaces.repositories import DocumentRepository
from knowledge_service.domain.models.document import KnowledgeDocument
from knowledge_service.infrastructure.database.models.document import DBDocument

class SQLAlchemyDocumentRepository(SQLAlchemyBaseRepository[KnowledgeDocument, DBDocument], DocumentRepository):
    def __init__(self, session):
        super().__init__(session, KnowledgeDocument, DBDocument)

    def _to_domain(self, db_obj: DBDocument) -> KnowledgeDocument:
        # Override to map 'id' to 'knowledge_id'
        data = {}
        for c in db_obj.__table__.columns:
            val = getattr(db_obj, c.name + "_" if c.name == "metadata" else c.name)
            if c.name == "id":
                data["knowledge_id"] = val
            else:
                data[c.name] = val
        return self.model_cls(**data)

    def _to_db(self, obj: KnowledgeDocument) -> DBDocument:
        # Override to map 'knowledge_id' to 'id'
        data = obj.model_dump()
        
        # We don't persist the relationships list directly in the documents table
        if "relationships" in data:
            data.pop("relationships")
            
        if "metadata" in data:
            data["metadata_"] = data.pop("metadata")
            
        if "knowledge_id" in data:
            data["id"] = data.pop("knowledge_id")
            
        return self.db_model_cls(**data)

    async def delete_document_cascade(self, document_id: UUID) -> None:
        stmt = delete(DBDocument).where(DBDocument.id == document_id)
        # Because foreign keys are set to ON DELETE CASCADE for chunks/embeddings,
        # deleting the document here will automatically cascade down.
        await self.session.execute(stmt)
