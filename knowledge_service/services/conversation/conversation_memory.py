from typing import List, Dict, Any
from sqlalchemy.future import select
import uuid
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
from knowledge_service.infrastructure.database.models.conversation import MessageModel

class ConversationMemory:
    """
    Implements sliding window / summary strategy for retrieving conversation history.
    Prevents prompt explosion.
    """
    def __init__(self, uow: SQLAlchemyUnitOfWork):
        self.uow = uow

    async def get_recent_messages(self, chat_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Retrieves the last N messages (Sliding Window).
        """
        async with self.uow:
            stmt = (
                select(MessageModel)
                .where(MessageModel.chat_id == uuid.UUID(chat_id))
                .order_by(MessageModel.created_at.desc())
                .limit(limit)
            )
            result = await self.uow.session.execute(stmt)
            messages = result.scalars().all()
            
            # Return in chronological order (oldest to newest among the recent window)
            formatted = []
            for msg in reversed(messages):
                formatted.append({
                    "role": msg.role,
                    "content": msg.content
                })
            return formatted
