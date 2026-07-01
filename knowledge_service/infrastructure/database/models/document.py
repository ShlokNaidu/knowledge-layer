from sqlalchemy import Column, String, Integer, DateTime, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from knowledge_service.infrastructure.database.models.base import Base
import uuid
from datetime import datetime

class DBDocument(Base):
    __tablename__ = 'documents'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    chat_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    message_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    execution_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    request_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    
    source_agent = Column(String, nullable=False)
    source_version = Column(String, nullable=True)
    document_type = Column(String, nullable=False)
    title = Column(String, nullable=True)
    
    raw_content = Column(JSONB, nullable=False)
    searchable_content = Column(String, nullable=False)
    metadata_ = Column("metadata", JSONB, default=dict)
    
    chunking_strategy = Column(String, nullable=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        Index('ix_documents_metadata', metadata_, postgresql_using='gin'),
    )
