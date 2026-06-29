from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field

class KnowledgeLink(BaseModel):
    id: UUID
    source_id: UUID
    target_id: UUID
    relationship_type: str
    confidence_score: float = 1.0
    created_at: datetime = Field(default_factory=datetime.utcnow)
