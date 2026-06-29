from typing import Optional
from uuid import UUID
from sqlalchemy import select
from knowledge_service.infrastructure.repositories.base import SQLAlchemyBaseRepository
from knowledge_service.domain.interfaces.repositories import EmbeddingRepository
from knowledge_service.domain.models.chunk import Embedding
from knowledge_service.infrastructure.database.models.chunk import DBEmbedding

class SQLAlchemyEmbeddingRepository(SQLAlchemyBaseRepository[Embedding, DBEmbedding], EmbeddingRepository):
    def __init__(self, session):
        super().__init__(session, Embedding, DBEmbedding)

    def _to_domain(self, db_obj: DBEmbedding) -> Embedding:
        # Embedding vector is a string representation or list in DB, make sure it's list of floats
        data = {c.name: getattr(db_obj, c.name) for c in db_obj.__table__.columns}
        if isinstance(data["embedding"], str):
            import json
            data["embedding"] = json.loads(data["embedding"])
        elif hasattr(data["embedding"], "tolist"):
            data["embedding"] = data["embedding"].tolist()
        return Embedding(**data)

    async def get_by_chunk(self, chunk_id: UUID) -> Optional[Embedding]:
        stmt = select(DBEmbedding).where(DBEmbedding.chunk_id == chunk_id)
        result = await self.session.execute(stmt)
        db_obj = result.scalar_one_or_none()
        return self._to_domain(db_obj) if db_obj else None
