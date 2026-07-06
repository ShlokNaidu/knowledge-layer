import httpx
import json
import os
from pathlib import Path
from typing import Dict, Any
from verification.framework.base_module import VerificationModule
from verification.framework.timing import timing_framework
from verification.framework.error_classifier import classify

class PromptModule(VerificationModule):
    @property
    def name(self) -> str:
        return "09_Prompt"
        
    @property
    def description(self) -> str:
        return "Validates prompt synthesis and saves prompt artifacts."
        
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
        artifacts = {}
        
        base_url = config.get("api", {}).get("base_url", "http://127.0.0.1:8000")
        dataset_dir = Path(config.get("paths", {}).get("golden_dataset", "verification/fixtures/golden_dataset"))
        
        prompt_artifact_dir = config.get("paths", {}).get("artifacts", "verification/artifacts") + "/prompts"
        os.makedirs(prompt_artifact_dir, exist_ok=True)
        
        with open(dataset_dir / "queries.json", "r", encoding="utf-8") as f:
            queries = json.load(f)
            
        with timing_framework.measure(self.name, "prompt_validation"):
            async with httpx.AsyncClient(base_url=base_url, timeout=config.get("api", {}).get("timeout_seconds", 120.0)) as client:
                for i, q in enumerate(queries):
                    text = q["query"]
                    try:
                        resp = await client.post("/api/v1/knowledge/retrieve/debug", json={"query": text, "limit": 5})
                        if resp.status_code == 200:
                            data = resp.json()
                            prompt = data.get("returned_context", "")
                            
                            if not prompt:
                                errors.append(f"Query '{text}' resulted in an empty prompt.")
                                status = "FAIL"
                                continue
                                
                            artifact_path = f"{prompt_artifact_dir}/prompt_{i:03d}.md"
                            with open(artifact_path, "w", encoding="utf-8") as f:
                                f.write(prompt)
                            
                            artifacts[f"prompt_{i:03d}"] = artifact_path
                            logs.append(f"Saved prompt artifact to {artifact_path}")
                        else:
                            errors.append(f"API Error on query '{text}': {resp.status_code}")
                            status = "FAIL"
                    except Exception as e:
                        errors.append(f"Exception on query '{text}': {repr(e)}")
                        status = "FAIL"
                        error_class = classify(e).value
                        
        return {
            "status": status,
            "metrics": metrics,
            "logs": logs,
            "errors": errors,
            "artifacts": artifacts,
            "evidence": evidence,
            "error_classification": error_class
        }
