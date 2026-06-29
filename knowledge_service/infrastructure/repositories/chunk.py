from typing import List
from uuid import UUID
from sqlalchemy import select
from knowledge_service.infrastructure.repositories.base import SQLAlchemyBaseRepository
from knowledge_service.domain.interfaces.repositories import ChunkRepository
from knowledge_service.domain.models.chunk import Chunk
from knowledge_service.infrastructure.database.models.chunk import DBChunk

class SQLAlchemyChunkRepository(SQLAlchemyBaseRepository[Chunk, DBChunk], ChunkRepository):
    def __init__(self, session):
        super().__init__(session, Chunk, DBChunk)

    def _to_domain(self, db_obj: DBChunk) -> Chunk:
        # Avoid including `metadata_` in the mapping incorrectly, because the column is `metadata_` but domain is `metadata`
        data = {c.name: getattr(db_obj, c.name) for c in db_obj.__table__.columns if c.name != "metadata_"}
        data["metadata"] = db_obj.metadata_
        return Chunk(**data)

    def _to_db(self, obj: Chunk) -> DBChunk:
        data = obj.model_dump()
        data["metadata_"] = data.pop("metadata", {})
        return DBChunk(**data)

    async def get_by_document(self, document_id: UUID) -> List[Chunk]:
        stmt = select(DBChunk).where(DBChunk.document_id == document_id).order_by(DBChunk.chunk_index)
        result = await self.session.execute(stmt)
        return [self._to_domain(db_obj) for db_obj in result.scalars().all()]
