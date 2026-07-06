import uuid
from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
from knowledge_service.infrastructure.database.models.conversation import ChatSessionModel, MessageModel, PlannerLogModel
from sqlalchemy.future import select

class MessageInfo(BaseModel):
    id: str
    role: str
    content: str
    created_at: datetime
    citations: List[dict] = []

class ChatSessionInfo(BaseModel):
    id: str
    user_id: Optional[str]
    created_at: datetime
    messages: List[MessageInfo] = []

class SessionManager:
    """
    Manages chat sessions in PostgreSQL.
    """
    def __init__(self, uow: SQLAlchemyUnitOfWork):
        self.uow = uow

    async def get_or_create_session(self, chat_id: Optional[str], user_id: Optional[str] = None) -> ChatSessionInfo:
        async with self.uow:
            if chat_id:
                try:
                    chat_uuid = uuid.UUID(chat_id)
                except ValueError:
                    chat_uuid = uuid.uuid4()
            else:
                chat_uuid = uuid.uuid4()

            # Using core sqlalchemy inside the manager for speed
            stmt = select(ChatSessionModel).where(ChatSessionModel.id == chat_uuid)
            result = await self.uow.session.execute(stmt)
            session_model = result.scalars().first()

            if not session_model:
                session_model = ChatSessionModel(id=chat_uuid, user_id=uuid.UUID(user_id) if user_id else None)
                self.uow.session.add(session_model)
                await self.uow.session.commit()
                
            return ChatSessionInfo(
                id=str(session_model.id),
                user_id=str(session_model.user_id) if session_model.user_id else None,
                created_at=session_model.created_at
            )

    async def add_message(self, chat_id: str, role: str, content: str, citations: List[dict] = None) -> str:
        async with self.uow:
            msg_id = uuid.uuid4()
            msg = MessageModel(
                id=msg_id,
                chat_id=uuid.UUID(chat_id),
                role=role,
                content=content,
                citations=citations or []
            )
            self.uow.session.add(msg)
            await self.uow.session.commit()
            return str(msg_id)

    async def list_sessions(self) -> List[ChatSessionInfo]:
        async with self.uow:
            stmt = select(ChatSessionModel).order_by(ChatSessionModel.created_at.desc())
            result = await self.uow.session.execute(stmt)
            sessions = result.scalars().all()
            return [
                ChatSessionInfo(
                    id=str(s.id),
                    user_id=str(s.user_id) if s.user_id else None,
                    created_at=s.created_at
                ) for s in sessions
            ]

    async def get_session_messages(self, chat_id: str) -> List[MessageInfo]:
        async with self.uow:
            stmt = select(MessageModel).where(MessageModel.chat_id == uuid.UUID(chat_id)).order_by(MessageModel.created_at.asc())
            result = await self.uow.session.execute(stmt)
            messages = result.scalars().all()
            return [
                MessageInfo(
                    id=str(m.id),
                    role=m.role,
                    content=m.content,
                    created_at=m.created_at,
                    citations=m.citations or []
                ) for m in messages
            ]

    async def log_planner_decision(self, chat_id: str, plan_details: dict) -> None:
        async with self.uow:
            log_model = PlannerLogModel(
                chat_id=uuid.UUID(chat_id),
                intent=plan_details.get("intent"),
                retrieval_strategy=plan_details.get("strategy"),
                tool=plan_details.get("tool"),
                prompt_template=plan_details.get("prompt_template")
            )
            self.uow.session.add(log_model)
            await self.uow.session.commit()

    async def delete_session(self, chat_id: str) -> bool:
        async with self.uow:
            try:
                chat_uuid = uuid.UUID(chat_id)
            except ValueError:
                return False
                
            stmt = select(ChatSessionModel).where(ChatSessionModel.id == chat_uuid)
            result = await self.uow.session.execute(stmt)
            session_model = result.scalars().first()
            
            if session_model:
                await self.uow.session.delete(session_model)
                await self.uow.session.commit()
                return True
            return False
