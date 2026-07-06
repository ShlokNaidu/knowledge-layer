import uuid
import time
import logging
import json
from typing import Optional, Dict, Any, AsyncGenerator

from knowledge_service.services.planner.router import PlannerRouter
from knowledge_service.services.retrieval import RetrievalService
from knowledge_service.services.conversation.session_manager import SessionManager
from knowledge_service.services.conversation.conversation_memory import ConversationMemory
from knowledge_service.services.llm.base_provider import BaseLLMProvider
from knowledge_service.services.llm.answer_generator import AnswerGenerator
from knowledge_service.domain.models.search import SearchRequest

logger = logging.getLogger(__name__)

class ChatService:
    """
    Single execution entry point for Chat APIs.
    Orchestrates Planner -> Retrieval -> LLM Generation.
    """
    def __init__(
        self,
        retrieval_service: RetrievalService,
        llm_provider: BaseLLMProvider,
        session_manager: SessionManager,
        conversation_memory: ConversationMemory
    ):
        self.retrieval_service = retrieval_service
        self.llm_provider = llm_provider
        self.session_manager = session_manager
        self.conversation_memory = conversation_memory
        
        self.planner = PlannerRouter()
        self.answer_generator = AnswerGenerator(self.llm_provider)

    async def chat_stream(self, user_id: str, chat_id: Optional[str], query: str, request_id: str) -> AsyncGenerator[str, None]:
        """
        Executes the Agentic RAG flow and yields SSE JSON chunks.
        """
        start_time = time.perf_counter()
        
        # 1. Conversation Memory (Get or Create Session)
        session = await self.session_manager.get_or_create_session(chat_id, user_id)
        active_chat_id = session.id
        
        history = await self.conversation_memory.get_recent_messages(active_chat_id)
        
        # 2. Planner (Decides WHAT to do)
        plan_start = time.perf_counter()
        plan = self.planner.plan(query)
        plan_latency = (time.perf_counter() - plan_start) * 1000
        
        await self.session_manager.log_planner_decision(active_chat_id, plan.model_dump())
        
        # Yield metadata to client early if desired, but typically we yield tokens then metadata at the end.
        
        # 3. Retrieval (Decides HOW to do it)
        retrieval_start = time.perf_counter()
        search_req = SearchRequest(
            query=query,
            strategy=plan.retrieval_strategy,
            limit=plan.top_k,
            filters=plan.metadata_filters,
            request_id=request_id
        )
        
        retrieval_result = await self.retrieval_service.retrieve(search_req)
        retrieval_latency = (time.perf_counter() - retrieval_start) * 1000
        
        # 4. Answer Generation (Streaming)
        llm_start = time.perf_counter()
        
        full_answer = ""
        async for token in self.answer_generator.generate_answer_stream(
            query=query,
            context=retrieval_result.assembled_prompt,
            template=plan.prompt_template,
            history=history
        ):
            full_answer += token
            # SSE JSON payload
            yield json.dumps({"type": "token", "content": token}) + "\n"
            
        llm_latency = (time.perf_counter() - llm_start) * 1000
        
        # 5. Persist the turn
        await self.session_manager.add_message(active_chat_id, "user", query)
        
        citations_dump = [c.model_dump() for c in (retrieval_result.sources or [])]
        # Make UUIDs strings for JSON serialization
        for c in citations_dump:
            for k, v in c.items():
                if isinstance(v, uuid.UUID):
                    c[k] = str(v)
                    
        await self.session_manager.add_message(active_chat_id, "assistant", full_answer, citations_dump)
        
        # 6. Structured Observability Logging
        logger.info(
            f"[ChatService] request_id={request_id} chat_id={active_chat_id} "
            f"intent={plan.intent} strategy={plan.retrieval_strategy.name} "
            f"chunks={len(citations_dump)} "
            f"plan_ms={plan_latency:.2f} ret_ms={retrieval_latency:.2f} llm_ms={llm_latency:.2f}"
        )
        
        # 7. Yield final metadata payload
        final_payload = {
            "type": "metadata",
            "chat_id": active_chat_id,
            "citations": citations_dump,
            "planner": plan.model_dump(),
            "retrieval_metadata": retrieval_result.metadata,
            "latency_ms": {
                "planner": plan_latency,
                "retrieval": retrieval_latency,
                "llm": llm_latency,
                "total": (time.perf_counter() - start_time) * 1000
            }
        }
        yield json.dumps(final_payload) + "\n"
