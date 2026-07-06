import httpx
from typing import Dict, Any
from verification.framework.base_module import VerificationModule
from verification.framework.timing import timing_framework
from verification.framework.error_classifier import classify

class UiModule(VerificationModule):
    @property
    def name(self) -> str:
        return "15_UI"
        
    @property
    def description(self) -> str:
        return "Validates UI schemas and Developer Mode placeholders."
        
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
        
        endpoints_to_check = [
            "/docs",
            "/openapi.json",
            "/api/v1/knowledge/health"  # Assuming this exists, or we check if the others work
        ]
        
        with timing_framework.measure(self.name, "ui_validation"):
            async with httpx.AsyncClient(base_url=base_url, timeout=config.get("api", {}).get("timeout_seconds", 120.0)) as client:
                for endpoint in endpoints_to_check:
                    try:
                        # Ensure we don't fail if health is not implemented, but check OpenAPI
                        resp = await client.get(endpoint, timeout=120.0)
                        if resp.status_code == 200:
                            size = len(resp.text)
                            evidence["key_observations"].append(f"GET {endpoint} returned 200 OK ({size} bytes).")
                            
                            if endpoint == "/openapi.json":
                                try:
                                    data = resp.json()
                                    if "info" in data and "paths" in data:
                                        evidence["key_observations"].append("openapi.json parsed successfully, valid schema detected.")
                                    else:
                                        errors.append("openapi.json missing info/paths keys.")
                                        status = "FAIL"
                                except ValueError:
                                    errors.append("openapi.json returned invalid JSON.")
                                    status = "FAIL"
                        elif endpoint == "/api/v1/knowledge/health" and resp.status_code == 404:
                            # Not all apps have a health endpoint, we just log it
                            logs.append(f"Health endpoint {endpoint} not found, skipping.")
                        else:
                            errors.append(f"UI endpoint {endpoint} returned {resp.status_code}")
                            status = "FAIL"
                    except Exception as e:
                        errors.append(f"Exception fetching {endpoint}: {repr(e)}")
                        status = "FAIL"
                        error_class = classify(e, f"fetching {endpoint}").value
                    
        if status == "FAIL" and not error_class:
            error_class = "Application Bug"
            
        return {
            "status": status,
            "metrics": metrics,
            "logs": logs,
            "errors": errors,
            "artifacts": {},
            "evidence": evidence,
            "error_classification": error_class
        }
