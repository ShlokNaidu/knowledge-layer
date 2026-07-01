from datetime import datetime
from typing import Dict, Any
from uuid import UUID
from pydantic import BaseModel, Field
from .enums import RelationshipType

class KnowledgeRelationship(BaseModel):
    relationship_type: RelationshipType
    target_knowledge_id: UUID
    metadata: Dict[str, Any] = Field(default_factory=dict)

# Keeping KnowledgeLink for DB compatibility, using Enums where appropriate
class KnowledgeLink(BaseModel):
    id: UUID
    source_id: UUID
    target_id: UUID
    relationship_type: RelationshipType
    confidence_score: float = 1.0
    created_at: datetime = Field(default_factory=datetime.utcnow)
