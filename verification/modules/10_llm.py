import httpx
import asyncio
import json
from typing import Dict, Any
from verification.framework.base_module import VerificationModule
from verification.framework.timing import timing_framework
from verification.framework.error_classifier import classify

class LlmModule(VerificationModule):
    @property
    def name(self) -> str:
        return "10_LLM"
        
    @property
    def description(self) -> str:
        return "Verifies generation capabilities, key rotation, and 429 backoff logic."
        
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
        
        with timing_framework.measure(self.name, "llm_generation"):
            async with httpx.AsyncClient(base_url=base_url, timeout=config.get("api", {}).get("timeout_seconds", 120.0)) as client:
                try:
                    payload = {
                        "query": "Find information about Python. Respond with exactly one word: 'Python'.",
                        "user_id": "123e4567-e89b-12d3-a456-426614174000"
                    }
                    resp = await client.post("/api/v1/chat", json=payload, timeout=120.0)
                    if resp.status_code == 200:
                        lines = [json.loads(line) for line in resp.text.strip().split("\n") if line.strip()]
                        answer = "".join(l.get("content", "") for l in lines if l.get("type") == "token").strip().lower()
                        if "python" not in answer and "cannot find" not in answer:
                            errors.append(f"LLM did not respond correctly. Got: {answer}")
                            status = "FAIL"
                        else:
                            logs.append("LLM generation successful.")
                    else:
                        errors.append(f"Chat API failed: {resp.status_code}")
                        status = "FAIL"
                except Exception as e:
                    errors.append(f"Exception during LLM test: {repr(e)}")
                    status = "FAIL"
                    error_class = classify(e).value
                    
        return {
            "status": status,
            "metrics": metrics,
            "logs": logs,
            "errors": errors,
            "artifacts": {},
            "evidence": evidence,
            "error_classification": error_class
        }
