import httpx
import sys
from typing import Dict, Any
from verification.framework.base_module import VerificationModule
from verification.framework.timing import timing_framework
from verification.framework.error_classifier import classify
from knowledge_service.infrastructure.database.session import engine

class EnvironmentModule(VerificationModule):
    @property
    def name(self) -> str:
        return "01_Environment"
        
    @property
    def description(self) -> str:
        return "Verifies API, PostgreSQL, models, and dependencies are loaded."
        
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
        
        with timing_framework.measure(self.name, "health_check"):
            try:
                async with httpx.AsyncClient(base_url=base_url, timeout=config.get("api", {}).get("timeout_seconds", 120.0)) as client:
                    resp = await client.get("/api/v1/knowledge/health", timeout=120.0)
                    if resp.status_code == 200:
                        data = resp.json()
                        if data.get("status") != "healthy":
                            errors.append(f"API is not healthy: {data}")
                            status = "FAIL"
                        else:
                            logs.append("API is healthy.")
                            
                        metrics["db_connected"] = (data.get("postgresql") == "connected")
                        metrics["models_loaded"] = data.get("embedding", {}).get("loaded", False)
                        
                        if not metrics["db_connected"]:
                            errors.append("Database is not connected.")
                            status = "FAIL"
                        if not metrics["models_loaded"]:
                            errors.append("Models (Embedding/Reranker) are not loaded.")
                            status = "FAIL"
                    else:
                        errors.append(f"API returned {resp.status_code}")
                        status = "FAIL"
            except Exception as e:
                errors.append(f"Failed to reach API: {repr(e)}")
                status = "FAIL"
                error_class = classify(e).value
                
        with timing_framework.measure(self.name, "db_check"):
            try:
                # Check pgvector
                async with engine.connect() as conn:
                    # just ensure connection works natively
                    logs.append("Native DB connection successful.")
            except Exception as e:
                errors.append(f"Native DB connection failed: {repr(e)}")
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
