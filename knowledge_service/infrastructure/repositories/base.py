from typing import TypeVar, Generic, List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from knowledge_service.domain.interfaces.repositories import BaseRepository

ModelType = TypeVar("ModelType")
DBModelType = TypeVar("DBModelType")

class SQLAlchemyBaseRepository(BaseRepository[ModelType], Generic[ModelType, DBModelType]):
    def __init__(self, session: AsyncSession, model_cls, db_model_cls):
        self.session = session
        self.model_cls = model_cls
        self.db_model_cls = db_model_cls

    def _to_domain(self, db_obj: DBModelType) -> ModelType:
        # Avoid accessing db_obj.metadata which conflicts with SQLAlchemy's MetaData
        data = {}
        for c in db_obj.__table__.columns:
            val = getattr(db_obj, c.name + "_" if c.name == "metadata" else c.name)
            data[c.name] = val
        return self.model_cls(**data)

    def _to_db(self, obj: ModelType) -> DBModelType:
        data = obj.model_dump()
        if "metadata" in data:
            data["metadata_"] = data.pop("metadata")
        return self.db_model_cls(**data)

    async def get(self, id: UUID) -> Optional[ModelType]:
        stmt = select(self.db_model_cls).where(self.db_model_cls.id == id)
        result = await self.session.execute(stmt)
        db_obj = result.scalar_one_or_none()
        return self._to_domain(db_obj) if db_obj else None

    async def list(self, skip: int = 0, limit: int = 100) -> List[ModelType]:
        stmt = select(self.db_model_cls).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return [self._to_domain(db_obj) for db_obj in result.scalars().all()]

    async def bulk_insert(self, objs: List[ModelType]) -> None:
        db_objs = [self._to_db(obj) for obj in objs]
        self.session.add_all(db_objs)
        await self.session.flush()

    async def bulk_update(self, objs: List[ModelType]) -> None:
        # Simplistic implementation relying on SQLAlchemy's session merge
        for obj in objs:
            await self.session.merge(self._to_db(obj))

    async def bulk_delete(self, ids: List[UUID]) -> None:
        stmt = delete(self.db_model_cls).where(self.db_model_cls.id.in_(ids))
        await self.session.execute(stmt)

    async def count(self) -> int:
        from sqlalchemy import func
        stmt = select(func.count()).select_from(self.db_model_cls)
        result = await self.session.execute(stmt)
        return result.scalar()
