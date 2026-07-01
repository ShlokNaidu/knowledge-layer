from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from pgvector.sqlalchemy import Vector
from knowledge_service.infrastructure.database.models.base import Base
from knowledge_service.config.embedding import embedding_settings
import uuid
from datetime import datetime

class DBChunk(Base):
    __tablename__ = 'chunks'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey('documents.id', ondelete='CASCADE'), nullable=False, index=True)
    chunk_text = Column(String, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    section_title = Column(String, nullable=True)
    metadata_ = Column("metadata", JSONB, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index('ix_chunks_metadata', metadata_, postgresql_using='gin'),
    )

class DBEmbedding(Base):
    __tablename__ = 'embeddings'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    chunk_id = Column(UUID(as_uuid=True), ForeignKey('chunks.id', ondelete='CASCADE'), nullable=False, index=True)
    embedding = Column(Vector(embedding_settings.dimensions), nullable=False)
    provider = Column(String, nullable=False)
    model_name = Column(String, nullable=False)
    model_version = Column(String, nullable=False)
    embedding_dimensions = Column(Integer, nullable=False)
    embedding_created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index(
            'ix_embeddings_vector',
            embedding,
            postgresql_using='hnsw',
            postgresql_with={'m': 16, 'ef_construction': 64},
            postgresql_ops={'embedding': 'vector_cosine_ops'}
        ),
    )
