import httpx
import json
from pathlib import Path
from typing import Dict, Any
from verification.framework.base_module import VerificationModule
from verification.framework.timing import timing_framework
from verification.framework.error_classifier import classify

class PlannerModule(VerificationModule):
    @property
    def name(self) -> str:
        return "07_Planner"
        
    @property
    def description(self) -> str:
        return "Deterministically tests planner intent, routing, and template selection."
        
    async def execute(self, config: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        metrics = {"passed_queries": 0, "failed_queries": 0, "determinism_runs": 0}
        logs = []
        errors = []
        status = "PASS"
        evidence = {
            "key_observations": [],
            "artifact_paths": []
        }
        error_class = None
        
        base_url = config.get("api", {}).get("base_url", "http://127.0.0.1:8000")
        dataset_dir = Path(config.get("paths", {}).get("golden_dataset", "verification/fixtures/golden_dataset"))
        
        try:
            with open(dataset_dir / "queries.json", "r", encoding="utf-8") as f:
                queries = json.load(f)
                
            with open(dataset_dir / "expected_planner.json", "r", encoding="utf-8") as f:
                expected_planner = json.load(f)
        except Exception as e:
            return {"status": "FAIL", "metrics": metrics, "logs": logs, "errors": [f"Missing dataset files: {e}"], "artifacts": {}, "evidence": evidence, "error_classification": "Configuration Error"}
            
        do_determinism = kwargs.get("determinism_check", False)
        runs_per_query = 2 if do_determinism else 1
        
        with timing_framework.measure(self.name, "planner_validation"):
            async with httpx.AsyncClient(base_url=base_url, timeout=config.get("api", {}).get("timeout_seconds", 120.0)) as client:
                for q in queries:
                    q_id = q["id"]
                    text = q["query"]
                    expected = expected_planner.get(q_id, {})
                    
                    try:
                        payload = {
                            "query": text,
                            "user_id": "123e4567-e89b-12d3-a456-426614174000",
                            "temperature": 0.0 # Force determinism where possible
                        }
                        
                        run_results = []
                        for _ in range(runs_per_query):
                            resp = await client.post("/api/v1/chat", json=payload)
                            if resp.status_code == 200:
                                lines = [json.loads(line) for line in resp.text.strip().split("\n") if line.strip()]
                                metadata_line = next((l for l in lines if l.get("type") == "metadata"), {})
                                run_results.append(metadata_line.get("planner", {}))
                            else:
                                raise Exception(f"API Error {resp.status_code}")
                                
                        # Verify against expected
                        planner = run_results[0]
                        intent = planner.get("intent")
                        strategy = planner.get("retrieval_strategy")
                        template = planner.get("prompt_template")
                        
                        mismatches = []
                        if intent != expected.get("intent"):
                            mismatches.append(f"Intent (Expected: {expected.get('intent')}, Got: {intent})")
                        if strategy != expected.get("retrieval_strategy"):
                            mismatches.append(f"Strategy (Expected: {expected.get('retrieval_strategy')}, Got: {strategy})")
                        if template != expected.get("prompt_template"):
                            mismatches.append(f"Template (Expected: {expected.get('prompt_template')}, Got: {template})")
                            
                        if mismatches:
                            errors.append(f"Query '{text}' planner mismatch: {', '.join(mismatches)}")
                            metrics["failed_queries"] += 1
                            status = "FAIL"
                            error_class = "Application Bug"
                        else:
                            logs.append(f"Query '{text}' matched planner expectations.")
                            metrics["passed_queries"] += 1
                            if q_id == "q1": # Sample evidence
                                evidence["key_observations"].append(f"Sample planner output for q1: {planner}")
                                
                        # Verify determinism
                        if do_determinism and len(run_results) == 2:
                            r1, r2 = run_results[0], run_results[1]
                            # Only compare routing decisions, not generated text
                            drift = []
                            for key in ["intent", "retrieval_strategy", "prompt_template", "tool"]:
                                if r1.get(key) != r2.get(key):
                                    drift.append(f"{key}: {r1.get(key)} != {r2.get(key)}")
                            if drift:
                                errors.append(f"Determinism drift on query '{text}': {', '.join(drift)}")
                                status = "FAIL"
                                error_class = "Regression"
                            else:
                                metrics["determinism_runs"] += 1
                                
                    except Exception as e:
                        errors.append(f"Exception on query '{text}': {repr(e)}")
                        metrics["failed_queries"] += 1
                        status = "FAIL"
                        error_class = classify(e, f"query {text}").value
                        
        if metrics["failed_queries"] > 0:
            status = "FAIL"
            if not error_class:
                error_class = "Application Bug"
                
        if do_determinism and metrics["determinism_runs"] == len(queries):
            evidence["key_observations"].append("Determinism check passed for all queries (routing identical across runs).")
            
        return {
            "status": status,
            "metrics": metrics,
            "logs": logs,
            "errors": errors,
            "artifacts": {},
            "evidence": evidence,
            "error_classification": error_class
        }
