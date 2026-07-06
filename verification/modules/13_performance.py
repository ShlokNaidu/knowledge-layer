from typing import Dict, Any
from verification.framework.base_module import VerificationModule
from verification.framework.timing import timing_framework
from verification.framework.error_classifier import classify

class PerformanceModule(VerificationModule):
    @property
    def name(self) -> str:
        return "13_Performance"
        
    @property
    def description(self) -> str:
        return "Aggregates and reports latency statistics collected across modules."
        
    async def execute(self, config: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        metrics = {}
        logs = []
        errors = []
        status = "PASS"
        
        
        evidence = {
            "key_observations": [],
            "artifact_paths": []
        }
        error_class = None# Timing framework has already been populated by previous modules
        summary = timing_framework.get_summary()
        aggregated = summary.get("aggregated", {})
        
        threshold_ms = config.get("thresholds", {}).get("latency_max_ms", 15000)
        
        for key, stats in aggregated.items():
            avg_ms = stats["average"] * 1000
            metrics[f"{key}_avg_ms"] = avg_ms
            logs.append(f"{key}: avg {avg_ms:.2f}ms (count: {stats['count']})")
            
            if avg_ms > threshold_ms:
                errors.append(f"Performance for {key} exceeded threshold: {avg_ms:.2f}ms > {threshold_ms}ms")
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
