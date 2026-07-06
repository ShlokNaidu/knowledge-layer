import httpx
import json
import asyncio
from pathlib import Path
from typing import Dict, Any
from verification.framework.base_module import VerificationModule
from verification.framework.timing import timing_framework
from verification.framework.error_classifier import classify

class IngestionModule(VerificationModule):
    @property
    def name(self) -> str:
        return "02_Ingestion"
        
    @property
    def description(self) -> str:
        return "Ingests the Golden Dataset via the REST API."
        
    async def execute(self, config: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        metrics = {"ingested": 0, "failed": 0, "total_bytes": 0}
        logs = []
        errors = []
        status = "PASS"
        
        
        evidence = {
            "key_observations": [],
            "artifact_paths": []
        }
        error_class = None
        base_url = config.get("api", {}).get("base_url", "http://127.0.0.1:8000")
        dataset_path = Path(config.get("paths", {}).get("golden_dataset", "verification/fixtures/golden_dataset")) / "documents"
        
        with timing_framework.measure(self.name, "golden_ingestion"):
            async with httpx.AsyncClient(base_url=base_url, timeout=120.0) as client:
                for json_file in dataset_path.rglob("*.json"):
                    try:
                        with open(json_file, "r", encoding="utf-8") as f:
                            payload = json.load(f)
                            
                        # Wrap it for the Knowledge Service if needed
                        # In endpoints we use IngestionRequest(payload=...)
                        req_payload = {"payload": payload}
                        
                        resp = await client.post("/api/v1/knowledge/ingest", json=req_payload)
                        if resp.status_code == 200:
                            metrics["ingested"] += 1
                            metrics["total_bytes"] += len(json.dumps(payload))
                            logs.append(f"Ingested {json_file.name}")
                        else:
                            metrics["failed"] += 1
                            errors.append(f"Failed to ingest {json_file.name}: {resp.status_code} - {resp.text}")
                            status = "FAIL"
                    except Exception as e:
                        metrics["failed"] += 1
                        errors.append(f"Exception on {json_file.name}: {repr(e)}")
                        status = "FAIL"
                        
        if metrics["ingested"] == 0:
            status = "FAIL"
            errors.append("No documents were ingested!")
            
        return {
            "status": status,
            "metrics": metrics,
            "logs": logs,
            "errors": errors,
            "artifacts": {},
            "evidence": evidence,
            "error_classification": error_class
        }
