from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
from knowledge_service.services.chat.chat_service import ChatService
from knowledge_service.services.retrieval import RetrievalService
from knowledge_service.services.conversation.session_manager import SessionManager
from knowledge_service.services.conversation.conversation_memory import ConversationMemory
from knowledge_service.services.llm.groq_provider import GroqProvider
from knowledge_service.services.llm.key_manager import KeyManager
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
from knowledge_service.infrastructure.database.session import async_session_maker
import uuid

router = APIRouter()

class ChatRequest(BaseModel):
    query: str
    user_id: str
    chat_id: Optional[str] = None
    request_id: Optional[str] = None
    
def get_chat_service() -> ChatService:
    uow = SQLAlchemyUnitOfWork(async_session_maker)
    session_manager = SessionManager(uow)
    conversation_memory = ConversationMemory(uow)
    retrieval_service = RetrievalService(uow)
    key_manager = KeyManager()
    llm_provider = GroqProvider(key_manager)
    return ChatService(retrieval_service, llm_provider, session_manager, conversation_memory)

@router.post("/chat")
async def chat_endpoint(
    request: ChatRequest,
    service: ChatService = Depends(get_chat_service)
):
    req_id = request.request_id or str(uuid.uuid4())
    generator = service.chat_stream(
        user_id=request.user_id,
        chat_id=request.chat_id,
        query=request.query,
        request_id=req_id
    )
    return StreamingResponse(generator, media_type="text/event-stream")

@router.post("/conversations/{chat_id}/messages")
async def conversation_messages_endpoint(
    chat_id: str,
    request: ChatRequest,
    service: ChatService = Depends(get_chat_service)
):
    req_id = request.request_id or str(uuid.uuid4())
    generator = service.chat_stream(
        user_id=request.user_id,
        chat_id=chat_id,
        query=request.query,
        request_id=req_id
    )
    return StreamingResponse(generator, media_type="text/event-stream")

@router.get("/conversations")
async def list_conversations(service: ChatService = Depends(get_chat_service)):
    return await service.session_manager.list_sessions()

@router.get("/conversations/{chat_id}/messages")
async def get_conversation_messages(chat_id: str, service: ChatService = Depends(get_chat_service)):
    return await service.session_manager.get_session_messages(chat_id)

@router.delete("/conversations/{chat_id}")
async def delete_conversation(chat_id: str, service: ChatService = Depends(get_chat_service)):
    success = await service.session_manager.delete_session(chat_id)
    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"status": "success", "message": f"Conversation {chat_id} deleted."}
