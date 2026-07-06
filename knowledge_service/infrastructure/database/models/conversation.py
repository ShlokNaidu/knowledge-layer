from sqlalchemy import Column, String, DateTime, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from .base import Base

class ChatSessionModel(Base):
    __tablename__ = "chat_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    metadata_col = Column("metadata", JSON, default=dict)
    
    messages = relationship("MessageModel", back_populates="session", cascade="all, delete-orphan")
    planner_logs = relationship("PlannerLogModel", back_populates="session", cascade="all, delete-orphan")

class MessageModel(Base):
    __tablename__ = "messages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    chat_id = Column(UUID(as_uuid=True), ForeignKey("chat_sessions.id", ondelete="CASCADE"))
    role = Column(String, nullable=False) # 'user' or 'assistant'
    content = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    citations = Column(JSON, default=list) # Store citations for assistant messages
    
    session = relationship("ChatSessionModel", back_populates="messages")

class PlannerLogModel(Base):
    __tablename__ = "planner_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    chat_id = Column(UUID(as_uuid=True), ForeignKey("chat_sessions.id", ondelete="CASCADE"))
    message_id = Column(UUID(as_uuid=True), nullable=True) # The user message that triggered this
    intent = Column(String)
    retrieval_strategy = Column(String)
    tool = Column(String)
    prompt_template = Column(String)
    latency_ms = Column(JSON, default=dict) # E.g., {"planner": 50, "retrieval": 200, "llm": 1500}
    retrieved_chunk_count = Column(JSON, default=dict)
    model_name = Column(String)
    masked_api_key = Column(String)
    token_usage = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    session = relationship("ChatSessionModel", back_populates="planner_logs")
