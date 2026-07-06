import httpx
import json
from pathlib import Path
from typing import Dict, Any
from verification.framework.base_module import VerificationModule
from verification.framework.timing import timing_framework
from verification.framework.error_classifier import classify

class RetrievalModule(VerificationModule):
    @property
    def name(self) -> str:
        return "08_Retrieval"
        
    @property
    def description(self) -> str:
        return "Validates retrieval pipeline (RRF, CrossEncoder, Top-K bounds, relevance)."
        
    async def execute(self, config: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        metrics = {"total_retrieved_chunks": 0}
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
            with open(dataset_dir / "expected_results.json", "r", encoding="utf-8") as f:
                expected_results = json.load(f)
        except Exception as e:
            return {"status": "FAIL", "metrics": metrics, "logs": logs, "errors": [f"Missing dataset files: {e}"], "artifacts": {}, "evidence": evidence, "error_classification": "Configuration Error"}
            
        with timing_framework.measure(self.name, "retrieval_validation"):
            async with httpx.AsyncClient(base_url=base_url, timeout=config.get("api", {}).get("timeout_seconds", 120.0)) as client:
                for q in queries:
                    q_id = q["id"]
                    text = q["query"]
                    expected_kws = expected_results.get(q_id, {}).get("required_keywords", [])
                    expected_max = expected_results.get(q_id, {}).get("max_chunks", 5)
                    
                    try:
                        resp = await client.post("/api/v1/knowledge/retrieve/debug", json={"query": text, "limit": expected_max})
                        if resp.status_code == 200:
                            data = resp.json()
                            post_rerank = data.get("post_rerank_candidates", [])
                            returned_context = data.get("returned_context", "")
                            
                            metrics["total_retrieved_chunks"] += len(post_rerank)
                            
                            if len(post_rerank) > expected_max:
                                errors.append(f"Query '{text}' returned {len(post_rerank)} chunks, exceeding max {expected_max}")
                                status = "FAIL"
                                error_class = "Application Bug"
                                
                            # 1. Reranker ordering proof
                            scores = [c.get("reranker_score", 0) for c in post_rerank]
                            if scores != sorted(scores, reverse=True):
                                errors.append(f"Query '{text}': Reranker scores are not in descending order: {scores}")
                                status = "FAIL"
                                error_class = "Application Bug"
                                
                            # 2. Dedup proof
                            chunk_ids = [c.get("chunk", {}).get("id") for c in post_rerank]
                            if len(chunk_ids) != len(set(chunk_ids)):
                                errors.append(f"Query '{text}': Found duplicate chunk IDs in final result")
                                status = "FAIL"
                                error_class = "Application Bug"
                                
                            # 3. Document mapping proof
                            doc_ids = [c.get("chunk", {}).get("document_id") for c in post_rerank]
                            if any(d is None for d in doc_ids):
                                errors.append(f"Query '{text}': Found chunk with null document_id")
                                status = "FAIL"
                                error_class = "Application Bug"
                                
                            # 4. Keyword relevance
                            if post_rerank and expected_kws:
                                top_chunk_text = post_rerank[0].get("chunk", {}).get("chunk_text", "").lower()
                                matched = any(kw.lower() in top_chunk_text for kw in expected_kws)
                                if not matched and expected_kws != ["default"]:
                                    errors.append(f"Query '{text}': Top chunk did not contain any expected keywords: {expected_kws}")
                                    status = "FAIL"
                                    error_class = "Regression"
                                    
                            # 5. Citation correctness (Substring inclusion)
                            if post_rerank:
                                top_chunk_text = post_rerank[0].get("chunk", {}).get("chunk_text", "")
                                # Check if a significant substring of top chunk is in the assembled context
                                # Trim to 50 chars to avoid whitespace/formatting mismatch issues
                                excerpt = top_chunk_text[:50].strip()
                                if excerpt and excerpt not in returned_context:
                                    errors.append(f"Query '{text}': Top chunk text not found in assembled context")
                                    status = "FAIL"
                                    error_class = "Application Bug"
                                    
                            # Evidence tracking
                            if q_id == "q1":
                                evidence["key_observations"].append(f"q1 top scores: {scores[:3]}")
                                evidence["key_observations"].append(f"q1 returned chunks: {len(post_rerank)}")
                                
                        else:
                            errors.append(f"API Error on query '{text}': {resp.status_code}")
                            status = "FAIL"
                            error_class = "Infrastructure Error"
                    except Exception as e:
                        errors.append(f"Exception on query '{text}': {repr(e)}")
                        status = "FAIL"
                        error_class = classify(e, f"query {text}").value
                        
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
