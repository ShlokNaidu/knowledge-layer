from typing import List
from uuid import UUID
from sqlalchemy import select
from knowledge_service.infrastructure.repositories.base import SQLAlchemyBaseRepository
from knowledge_service.domain.interfaces.repositories import KnowledgeRelationshipRepository
from knowledge_service.domain.models.relationship import KnowledgeLink
from knowledge_service.infrastructure.database.models.relationship import DBKnowledgeLink

class SQLAlchemyRelationshipRepository(SQLAlchemyBaseRepository[KnowledgeLink, DBKnowledgeLink], KnowledgeRelationshipRepository):
    def __init__(self, session):
        super().__init__(session, KnowledgeLink, DBKnowledgeLink)

    async def get_by_source(self, source_id: UUID) -> List[KnowledgeLink]:
        stmt = select(DBKnowledgeLink).where(DBKnowledgeLink.source_id == source_id)
        result = await self.session.execute(stmt)
        return [self._to_domain(db_obj) for db_obj in result.scalars().all()]

    async def get_by_target(self, target_id: UUID) -> List[KnowledgeLink]:
        stmt = select(DBKnowledgeLink).where(DBKnowledgeLink.target_id == target_id)
        result = await self.session.execute(stmt)
        return [self._to_domain(db_obj) for db_obj in result.scalars().all()]
