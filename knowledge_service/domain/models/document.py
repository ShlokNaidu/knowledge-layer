from pydantic import BaseModel, Field
from uuid import UUID
from typing import Optional, List, Dict, Any
from .enums import AgentType, DocumentType, ChunkingStrategy
from .relationship import KnowledgeRelationship

class KnowledgeDocument(BaseModel):
    knowledge_id: UUID
    user_id: Optional[UUID] = None
    chat_id: Optional[UUID] = None
    message_id: Optional[UUID] = None
    execution_id: Optional[UUID] = None
    request_id: Optional[UUID] = None
    
    source_agent: AgentType
    source_version: Optional[str] = None
    document_type: DocumentType
    title: Optional[str] = None
    
    raw_content: Dict[str, Any]
    searchable_content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    relationships: List[KnowledgeRelationship] = Field(default_factory=list)
    chunking_strategy: ChunkingStrategy
