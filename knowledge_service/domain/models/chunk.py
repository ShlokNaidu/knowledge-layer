from datetime import datetime
from typing import Dict, Any, Optional
from uuid import UUID
from pydantic import BaseModel, Field

class Chunk(BaseModel):
    id: UUID
    document_id: UUID
    chunk_text: str
    chunk_index: int
    section_title: str | None = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Embedding(BaseModel):
    id: UUID
    chunk_id: UUID
    embedding: list[float]
    provider: str
    model_name: str
    model_version: str
    embedding_dimensions: int
    embedding_created_at: datetime = Field(default_factory=datetime.utcnow)
