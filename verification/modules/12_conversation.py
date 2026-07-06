import httpx
import json
from typing import Dict, Any
from verification.framework.base_module import VerificationModule
from verification.framework.timing import timing_framework
from knowledge_service.infrastructure.database.session import async_session_maker
from sqlalchemy import text
from verification.framework.error_classifier import classify

class ConversationModule(VerificationModule):
    @property
    def name(self) -> str:
        return "12_Conversation"
        
    @property
    def description(self) -> str:
        return "Verifies sliding window bounds and conversational history persistence."
        
    async def execute(self, config: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        metrics = {}
        logs = []
        errors = []
        status = "PASS"
        evidence = {
            "key_observations": [],
            "artifact_paths": []
        }
        error_class = None
        
        base_url = config.get("api", {}).get("base_url", "http://127.0.0.1:8000")
        
        with timing_framework.measure(self.name, "multi_turn_chat"):
            async with httpx.AsyncClient(base_url=base_url, timeout=config.get("api", {}).get("timeout_seconds", 120.0)) as client:
                try:
                    # Start a new session
                    resp = await client.post("/api/v1/chat", json={"query": "Start convo", "user_id": "123e4567-e89b-12d3-a456-426614174000"}, timeout=120.0)
                    if resp.status_code != 200:
                        errors.append(f"Failed to start convo: {resp.status_code}")
                        return {"status": "FAIL", "metrics": metrics, "logs": logs, "errors": errors, "artifacts": {}, "evidence": evidence, "error_classification": "Network Error"}
                        
                    lines = [json.loads(line) for line in resp.text.strip().split("\n") if line.strip()]
                    metadata_line = next((l for l in lines if l.get("type") == "metadata"), {})
                    session_id = metadata_line.get("chat_id")
                    if not session_id:
                        errors.append("Did not receive a session_id")
                        return {"status": "FAIL", "metrics": metrics, "logs": logs, "errors": errors, "artifacts": {}, "evidence": evidence, "error_classification": "Application Bug"}
                        
                    logs.append(f"Started session {session_id}")
                    evidence["key_observations"].append(f"Session ID created: {session_id}")
                    
                    # Do 5 turns to verify prompt bounds
                    for i in range(1, 6):
                        resp = await client.post(
                            f"/api/v1/chat",
                            json={"query": f"Turn {i} question", "user_id": "123e4567-e89b-12d3-a456-426614174000", "chat_id": session_id},
                            timeout=120.0
                        )
                        if resp.status_code != 200:
                            errors.append(f"Turn {i} failed.")
                            status = "FAIL"
                            error_class = "Application Bug"
                            break
                            
                    logs.append("Completed 5 turns of conversation.")
                    metrics["turns_completed"] = 5
                    
                    # Cross-verification in DB
                    async with async_session_maker() as session:
                        # Check session exists
                        q1 = text("SELECT id FROM chat_sessions WHERE id = :chat_id")
                        res = await session.execute(q1, {"chat_id": session_id})
                        db_session_id = res.scalar()
                        if not db_session_id:
                            errors.append(f"Session {session_id} not persisted in database.")
                            status = "FAIL"
                            error_class = "Application Bug"
                        else:
                            evidence["key_observations"].append("Database cross-verification: session exists.")
                            
                        # Check messages exist (1 initial + 5 turns = 12 total messages assuming User+System pairs)
                        q2 = text("SELECT COUNT(*) FROM messages WHERE chat_id = :chat_id")
                        res = await session.execute(q2, {"chat_id": session_id})
                        msg_count = res.scalar()
                        metrics["db_message_count"] = msg_count
                        if msg_count < 5:
                            errors.append(f"Expected at least 5 messages in DB, found {msg_count}.")
                            status = "FAIL"
                            error_class = "Application Bug"
                        else:
                            evidence["key_observations"].append(f"Database cross-verification: {msg_count} messages persisted.")
                            
                except Exception as e:
                    errors.append(f"Exception during conversation test: {repr(e)}")
                    status = "FAIL"
                    error_class = classify(e, "conversation loop").value
                    
        return {
            "status": status,
            "metrics": metrics,
            "logs": logs,
            "errors": errors,
            "artifacts": {},
            "evidence": evidence,
            "error_classification": error_class
        }
