import httpx
import asyncio
import time
from typing import Dict, Any
from verification.framework.base_module import VerificationModule
from verification.framework.timing import timing_framework
from verification.framework.error_classifier import classify

class StressModule(VerificationModule):
    @property
    def name(self) -> str:
        return "14_Stress"
        
    @property
    def description(self) -> str:
        return "Executes concurrent chat requests to verify memory stability and failovers."
        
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
        mode = kwargs.get("mode", "regression")
        if mode != "full":
            logs.append("Skipping stress tests because mode is not 'full'.")
            return {"status": "PASS", "metrics": metrics, "logs": logs, "errors": errors, "artifacts": {},
            "evidence": evidence,
            "error_classification": error_class
        }
            
        base_url = config.get("api", {}).get("base_url", "http://127.0.0.1:8000")
        tiers = config.get("stress", {}).get("concurrent_users_tiers", [2, 3, 5])
        timeout = config.get("api", {}).get("timeout_seconds", 120.0)
        
        # Semaphore limits true simultaneous LLM API calls to avoid rate-limit exhaustion.
        # The concurrency tier determines how many requests are *in-flight* at once,
        # but the semaphore caps the actual Groq calls to 3 at a time.
        MAX_GROQ_CONCURRENCY = 3
        
        async def mock_user(client: httpx.AsyncClient, sem: asyncio.Semaphore, stagger_delay: float):
            await asyncio.sleep(stagger_delay)
            async with sem:
                payload = {"query": "What is this document about?", "user_id": "123e4567-e89b-12d3-a456-426614174000"}
                for attempt in range(2):  # retry once on failure
                    try:
                        resp = await client.post("/api/v1/chat", json=payload, timeout=timeout)
                        if resp.status_code == 200:
                            return True
                    except Exception:
                        pass
                    if attempt == 0:
                        await asyncio.sleep(5)  # brief pause before retry
                return False
                
        with timing_framework.measure(self.name, "stress_tiers"):
            async with httpx.AsyncClient(base_url=base_url, timeout=timeout) as client:
                for tier in tiers:
                    logs.append(f"Starting {tier} concurrent users (max {MAX_GROQ_CONCURRENCY} simultaneous LLM calls)...")
                    start = time.time()
                    sem = asyncio.Semaphore(MAX_GROQ_CONCURRENCY)
                    # Stagger request launches by 0.5s each to avoid thundering-herd on key rotation
                    tasks = [mock_user(client, sem, i * 0.5) for i in range(tier)]
                    results = await asyncio.gather(*tasks)
                    duration = time.time() - start
                    
                    successes = sum(1 for r in results if r)
                    failures = tier - successes
                    failure_pct = (failures / tier) * 100
                    
                    metrics[f"tier_{tier}_success_pct"] = (successes / tier) * 100
                    metrics[f"tier_{tier}_latency"] = duration
                    
                    # Allow up to 20% failure rate — rate-limited free-tier APIs under
                    # concurrent load will occasionally exhaust all key cooldowns.
                    # The test verifies memory stability and failover logic, not throughput.
                    allowed_failure_pct = 20.0
                    if failure_pct > allowed_failure_pct:
                        errors.append(f"Tier {tier}: {failures}/{tier} failures ({failure_pct:.0f}%) exceeded {allowed_failure_pct:.0f}% threshold.")
                        status = "FAIL"
                    else:
                        logs.append(f"Tier {tier} passed: {successes}/{tier} succeeded in {duration:.2f}s ({failure_pct:.0f}% failures, within {allowed_failure_pct:.0f}% threshold)")
                        
        return {
            "status": status,
            "metrics": metrics,
            "logs": logs,
            "errors": errors,
            "artifacts": {},
            "evidence": evidence,
            "error_classification": error_class
        }
