from datetime import datetime
from typing import Dict, Any, Optional
from uuid import UUID
from pydantic import BaseModel, Field

class Document(BaseModel):
    id: UUID
    source_agent_id: UUID
    document_type: str
    raw_content: Dict[str, Any]
    normalized_content: Dict[str, Any]
    markdown_content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    version: int = 1
