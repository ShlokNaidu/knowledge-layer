from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from uuid import UUID
from knowledge_service.domain.models.enums import RetrievalStrategy

class RetrievalPlan(BaseModel):
    intent: str
    retrieval_strategy: RetrievalStrategy
    tool: str
    prompt_template: str = "DEFAULT"
    top_k: int = 10
    metadata_filters: Dict[str, Any] = Field(default_factory=dict)
    reranking_enabled: bool = True
    compression_enabled: bool = False
    decision_trace: Optional[Dict[str, Any]] = None

class Citation(BaseModel):
    document_id: UUID
    knowledge_id: UUID
    chunk_id: UUID
    page: Optional[int] = None
    source_agent: str
    similarity_score: float
    reranker_score: Optional[float] = None
