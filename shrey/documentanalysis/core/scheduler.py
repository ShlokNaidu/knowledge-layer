"""
Inscriptor V7 — Proactive Token Scheduler

Prevents Groq 429 errors by rejecting or downgrading requests before they are fired.
Enforces 14k TPM and 100k TPD Free Tier Limits.
"""

import asyncio
import time
import logging
from dataclasses import dataclass
from config import GROQ_MODEL, GROQ_FAST_MODEL, GROQ_MODEL_LIMITS, GROQ_API_KEY

logger = logging.getLogger("inscriptor.scheduler")

@dataclass
class SchedulerDirective:
    approved: bool
    model_to_use: str
    reason: str = ""

class ProactiveScheduler:
    def __init__(self, num_keys: int = 1):
        self.num_keys = num_keys
        
        # Per-model tracking: { model_id: {"tpm_used": 0, "window_start": time.time()} }
        self.models_state = {}
        
        # TPD is usually org-wide or model-wide. For safety, we track it globally or per model.
        # Based on Groq, TPD is per-model.
        self.lock = asyncio.Lock()
        
    def _get_model_state(self, model: str):
        if model not in self.models_state:
            self.models_state[model] = {
                "tpm_used": 0, 
                "tpm_window_start": time.time(),
                "tpd_used": 0,
                "tpd_window_start": time.time()
            }
        return self.models_state[model]
        
    def _get_model_limits(self, model: str):
        limits = GROQ_MODEL_LIMITS.get(model, {"tpm": 14000, "tpd": 100000})
        # Scale TPM by number of keys if we round-robin
        return {
            "tpm": limits["tpm"] * self.num_keys,
            "tpd": limits["tpd"] if limits["tpd"] > 0 else 1000000 # 0 means unlimited in config
        }
        
    async def request_budget(self, estimated_prompt_tokens: int, max_completion_tokens: int, preferred_model: str) -> SchedulerDirective:
        """
        Evaluate if the requested budget fits. 
        Pauses via asyncio.sleep if the TPM limit is reached for the specific model.
        """
        selected_model = preferred_model or GROQ_MODEL
        projected_cost = estimated_prompt_tokens + max_completion_tokens
        
        logger.info(
            f"SCHEDULER_MODEL_SELECTION | "
            f"preferred={preferred_model} | "
            f"selected={selected_model}"
        )
        
        limits = self._get_model_limits(selected_model)
        
        if projected_cost > limits["tpm"]:
            return SchedulerDirective(approved=False, model_to_use=selected_model, reason=f"Projected cost ({projected_cost}) exceeds model TPM bandwidth ({limits['tpm']})")
            
        async with self.lock:
            while True:
                now = time.time()
                state = self._get_model_state(selected_model)
                
                # Reset TPM Window
                if now - state["tpm_window_start"] >= 60.0:
                    state["tpm_used"] = 0
                    state["tpm_window_start"] = now
                    
                # Reset TPD Window (24 hours)
                if now - state["tpd_window_start"] >= 86400.0:
                    state["tpd_used"] = 0
                    state["tpd_window_start"] = now
                    
                if state["tpd_used"] + projected_cost > limits["tpd"]:
                    logger.error(f"TPD Limit Reached for {selected_model}. Cannot process further requests today.")
                    return SchedulerDirective(approved=False, model_to_use=selected_model, reason="TPD Limit Exceeded")
                    
                if state["tpm_used"] + projected_cost <= limits["tpm"]:
                    state["tpm_used"] += projected_cost
                    state["tpd_used"] += projected_cost
                    return SchedulerDirective(approved=True, model_to_use=selected_model, reason="Budget OK")
                    
                # Need to wait (holds lock to serialize queue for this model)
                time_to_wait = 60.0 - (now - state["tpm_window_start"])
                
                logger.info(f"TPM Limit Reached for {selected_model} ({state['tpm_used']}/{limits['tpm']}). Pausing extraction for {time_to_wait:.1f}s...")
                await asyncio.sleep(time_to_wait)
                
    def check_tpd_available(self, projected_cost: int, model: str = None) -> bool:
        """Synchronous check before processing a document to fail fast on TPD exhaust."""
        model = model or GROQ_MODEL
        now = time.time()
        state = self._get_model_state(model)
        limits = self._get_model_limits(model)
        
        if now - state["tpd_window_start"] >= 86400.0:
            state["tpd_used"] = 0
            state["tpd_window_start"] = now
            
        return state["tpd_used"] + projected_cost <= limits["tpd"]

_raw_keys = GROQ_API_KEY.split(",") if GROQ_API_KEY else []
_valid_keys = [k.strip() for k in _raw_keys if k.strip()]
_num_keys = max(1, len(_valid_keys))

# Global singleton
groq_tpm_scheduler = ProactiveScheduler(num_keys=_num_keys)
