from typing import Dict, Any, Optional, List
from uuid import UUID
from pydantic import BaseModel, Field
from datetime import datetime

from .document import KnowledgeDocument
from .chunk import Chunk
from .enums import RetrievalStrategy

class SearchRequest(BaseModel):
    query: str
    limit: int = 10
    filters: Dict[str, Any] = Field(default_factory=dict)
    strategy: Optional[RetrievalStrategy] = None
    request_id: Optional[str] = None

class SearchResult(BaseModel):
    chunk_id: UUID
    document_id: UUID
    knowledge_id: UUID
    
    chunk: Chunk
    originating_document: KnowledgeDocument
    
    similarity_score: float
    reranker_score: Optional[float] = None
    
    metadata: Dict[str, Any] = Field(default_factory=dict)
    retrieval_strategy: RetrievalStrategy
    latency_ms: float
    ranking_position: int

class QueryFilters(BaseModel):
    user_id: Optional[UUID] = None
    chat_id: Optional[UUID] = None
    execution_id: Optional[UUID] = None
    request_id: Optional[UUID] = None
    
    source_agent: Optional[str] = None
    document_type: Optional[str] = None
    language: Optional[str] = None
    framework: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    
    created_after: Optional[datetime] = None
    created_before: Optional[datetime] = None

class QueryContext(BaseModel):
    raw_query: str
    normalized_query: Optional[str] = None
    rewritten_query: Optional[str] = None
    semantic_query: str
    query_embedding: Optional[List[float]] = None
    filters: QueryFilters = Field(default_factory=QueryFilters)
    limit: int = 10
    strategy: Optional[RetrievalStrategy] = None
    retrieval_options: Dict[str, Any] = Field(default_factory=dict)
