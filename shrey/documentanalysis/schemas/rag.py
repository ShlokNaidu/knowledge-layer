from pydantic import BaseModel
from typing import Any, Dict

class RetrievedChunk(BaseModel):
    chunk_id: str
    text: str
    source_document_id: str
    score: float
    metadata: Dict[str, Any]  # page_range, section_id, archetype, etc.
