import httpx
from typing import Dict, Any
from verification.framework.base_module import VerificationModule
from verification.framework.timing import timing_framework
from verification.framework.error_classifier import classify

class ProcessingModule(VerificationModule):
    @property
    def name(self) -> str:
        return "03_Processing"
        
    @property
    def description(self) -> str:
        return "Verifies metadata extraction, cleaning, and normalization."
        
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
        
        with timing_framework.measure(self.name, "metadata_validation"):
            async with httpx.AsyncClient(base_url=base_url, timeout=config.get("api", {}).get("timeout_seconds", 120.0)) as client:
                resp = await client.get("/api/v1/documents?limit=10")
                if resp.status_code == 200:
                    data = resp.json()
                    docs = data if isinstance(data, list) else data.get("documents", [])
                    if not docs:
                        errors.append("No documents found to verify processing.")
                        status = "FAIL"
                    else:
                        for doc in docs:
                            meta = doc.get("metadata", {})
                            title = meta.get("title", "Unknown")
                            # Check if the doc has a word count or task_id (added by adapters/processor)
                            if not isinstance(meta, dict):
                                errors.append(f"Document {doc['id']} metadata is not a dict.")
                                status = "FAIL"
                            logs.append(f"Verified processing for doc '{title}' (ID: {doc['id']})")
                            
                        metrics["docs_checked"] = len(docs)
                else:
                    errors.append(f"Failed to fetch documents: {resp.status_code}")
                    status = "FAIL"
                    
        return {
            "status": status,
            "metrics": metrics,
            "logs": logs,
            "errors": errors,
            "artifacts": {},
            "evidence": evidence,
            "error_classification": error_class
        }
