import httpx
import time
import json
from typing import Dict, Any
from verification.framework.base_module import VerificationModule
from verification.framework.timing import timing_framework
from verification.framework.error_classifier import classify

class StreamingModule(VerificationModule):
    @property
    def name(self) -> str:
        return "11_Streaming"
        
    @property
    def description(self) -> str:
        return "Verifies SSE streaming and measures TTFT & Tokens/sec."
        
    async def execute(self, config: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        metrics = {"ttft_ms": 0, "tokens_sec": 0.0, "total_tokens": 0}
        logs = []
        errors = []
        status = "PASS"
        
        
        evidence = {
            "key_observations": [],
            "artifact_paths": []
        }
        error_class = None
        base_url = config.get("api", {}).get("base_url", "http://127.0.0.1:8000")
        
        with timing_framework.measure(self.name, "streaming_metrics"):
            try:
                payload = {
                    "query": "Write a 50 word essay about Python.",
                    "user_id": "123e4567-e89b-12d3-a456-426614174000"
                }
                start_time = time.time()
                first_token_time = None
                tokens_received = 0
                
                async with httpx.AsyncClient(base_url=base_url, timeout=config.get("api", {}).get("timeout_seconds", 120.0)) as client:
                    async with client.stream("POST", "/api/v1/chat", json=payload, timeout=120.0) as resp:
                        if resp.status_code != 200:
                            errors.append(f"Streaming API failed: {resp.status_code}")
                            status = "FAIL"
                        else:
                            async for chunk in resp.aiter_text():
                                if chunk:
                                    # Very basic token counting via whitespace splitting on SSE payloads
                                    for line in chunk.split('\n'):
                                        if line.strip():
                                            if not first_token_time:
                                                first_token_time = time.time()
                                            
                                            try:
                                                data_json = json.loads(line.strip())
                                                if data_json.get("type") == "token":
                                                    # naive token count based on len
                                                    tokens_received += 1
                                            except:
                                                pass
                                                
                end_time = time.time()
                
                if first_token_time:
                    metrics["ttft_ms"] = (first_token_time - start_time) * 1000
                    total_time = end_time - first_token_time
                    if total_time > 0:
                        metrics["tokens_sec"] = tokens_received / total_time
                    metrics["total_tokens"] = tokens_received
                    
                    logs.append(f"TTFT: {metrics['ttft_ms']:.2f}ms, Tokens/Sec: {metrics['tokens_sec']:.2f}")
                else:
                    errors.append("No tokens were streamed.")
                    status = "FAIL"
                    
            except Exception as e:
                errors.append(f"Exception during streaming test: {repr(e)}")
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
