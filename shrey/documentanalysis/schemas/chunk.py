from pydantic import BaseModel, Field
from typing import List, Optional

class DocumentChunk(BaseModel):
    chunk_id: str
    text: str
    archetype: str
    source_pages: List[int] = Field(default_factory=list)
    parent_id: Optional[str] = None
    children_ids: List[str] = Field(default_factory=list)
