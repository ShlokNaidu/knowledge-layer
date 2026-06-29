from sqlalchemy import Column, String, Integer, DateTime, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from knowledge_service.infrastructure.database.models.base import Base
import uuid
from datetime import datetime

class DBDocument(Base):
    __tablename__ = 'documents'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_agent_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    document_type = Column(String, nullable=False)
    raw_content = Column(JSONB, nullable=False)
    normalized_content = Column(JSONB, nullable=False)
    markdown_content = Column(String, nullable=False)
    metadata_ = Column("metadata", JSONB, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    version = Column(Integer, default=1)

    __table_args__ = (
        Index('ix_documents_metadata', metadata_, postgresql_using='gin'),
    )
