import time
from typing import Dict, Any

class TimingFramework:
    def __init__(self):
        self.timings = []
        
    def measure(self, subsystem_name: str, phase: str = "execution"):
        """Context manager to measure latency of a block."""
        class TimingContext:
            def __init__(self, parent, name, ph):
                self.parent = parent
                self.name = name
                self.phase = ph
                self.start_time = 0
                
            def __enter__(self):
                self.start_time = time.time()
                return self
                
            def __exit__(self, exc_type, exc_val, exc_tb):
                end_time = time.time()
                duration = end_time - self.start_time
                self.parent.timings.append({
                    "subsystem": self.name,
                    "phase": self.phase,
                    "start_time": self.start_time,
                    "end_time": end_time,
                    "duration": duration,
                    "error": exc_type is not None
                })
        return TimingContext(self, subsystem_name, phase)
        
    def get_summary(self) -> Dict[str, Any]:
        """Aggregate statistics."""
        summary = {}
        for t in self.timings:
            key = f"{t['subsystem']}_{t['phase']}"
            if key not in summary:
                summary[key] = []
            summary[key].append(t["duration"])
            
        aggregated = {}
        for k, v in summary.items():
            aggregated[k] = {
                "average": sum(v) / len(v),
                "min": min(v),
                "max": max(v),
                "count": len(v)
            }
        return {
            "raw": self.timings,
            "aggregated": aggregated
        }

timing_framework = TimingFramework()
