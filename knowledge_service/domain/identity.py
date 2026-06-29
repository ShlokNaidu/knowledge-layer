from uuid import UUID
from pydantic import BaseModel, Field

class BaseIdentity(BaseModel):
    id: UUID

class RequestIdentity(BaseModel):
    user_id: str | None = None
    chat_id: str | None = None
    message_id: str | None = None
    execution_id: str | None = None
    request_id: str | None = None

class KnowledgeIdentity(BaseModel):
    knowledge_id: UUID
    document_id: UUID
    chunk_id: UUID | None = None
