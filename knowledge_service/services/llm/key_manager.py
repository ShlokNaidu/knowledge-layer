import os
import time
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class KeyManager:
    """
    Production-ready key management for Groq API keys.
    Handles round-robin rotation, cooldowns, 429 recovery, and health tracking.
    Never exposes actual keys in logs.
    """
    def __init__(self):
        self.keys = []
        for i in range(1, 8):
            key = os.environ.get(f"GROQ_API_KEY_{i}")
            if key:
                self.keys.append({
                    "id": f"KEY_{i}",
                    "value": key,
                    "cooldown_until": 0,
                    "failures": 0,
                    "requests": 0
                })
        
        self.current_idx = 0
        
    def get_next_key(self) -> Dict[str, Any]:
        """
        Gets the next healthy key using round-robin.
        """
        if not self.keys:
            # Fallback to single GROQ_API_KEY if rotation isn't configured
            fallback = os.environ.get("GROQ_API_KEY")
            if fallback:
                return {"id": "DEFAULT_KEY", "value": fallback}
            raise RuntimeError("No GROQ_API_KEY configured in environment.")

        start_idx = self.current_idx
        now = time.time()
        
        while True:
            key_data = self.keys[self.current_idx]
            self.current_idx = (self.current_idx + 1) % len(self.keys)
            
            if key_data["cooldown_until"] < now:
                key_data["requests"] += 1
                return key_data
                
            if self.current_idx == start_idx:
                raise RuntimeError("Service Unavailable: All LLM API keys are currently exhausted or on cooldown.")

    def report_failure(self, key_id: str, is_rate_limit: bool = False):
        """
        Reports a failure for a key, applying cooldowns if necessary.
        """
        if key_id == "DEFAULT_KEY":
            return
            
        for key_data in self.keys:
            if key_data["id"] == key_id:
                key_data["failures"] += 1
                if is_rate_limit:
                    logger.warning(f"[KeyManager] Key {key_id} hit rate limit. Applying 60s cooldown.")
                    key_data["cooldown_until"] = time.time() + 60
                else:
                    logger.warning(f"[KeyManager] Key {key_id} encountered an error. Applying 10s cooldown.")
                    key_data["cooldown_until"] = time.time() + 10
                break
