import httpx
from typing import Dict, Any
from verification.framework.base_module import VerificationModule
from verification.framework.timing import timing_framework
from verification.framework.error_classifier import classify

class ChunkingModule(VerificationModule):
    @property
    def name(self) -> str:
        return "04_Chunking"
        
    @property
    def description(self) -> str:
        return "Validates chunk sizes, distributions, and chunker execution."
        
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
        
        with timing_framework.measure(self.name, "chunk_distribution"):
            async with httpx.AsyncClient(base_url=base_url, timeout=config.get("api", {}).get("timeout_seconds", 120.0)) as client:
                resp = await client.get("/api/v1/knowledge/stats")
                if resp.status_code == 200:
                    data = resp.json()
                    metrics["total_chunks"] = data.get("total_chunks", 0)
                    metrics["average_chunk_size"] = data.get("average_chunk_size", 0)
                    
                    if metrics["total_chunks"] == 0:
                        errors.append("No chunks were created during ingestion!")
                        status = "FAIL"
                    elif metrics["average_chunk_size"] > 4000:
                        errors.append(f"Average chunk size ({metrics['average_chunk_size']}) is suspiciously large. Fallback chunker may be failing.")
                        status = "FAIL"
                    else:
                        logs.append(f"Chunk sizes look normal. Average chars: {metrics['average_chunk_size']}")
                else:
                    errors.append(f"Failed to fetch stats: {resp.status_code}")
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
