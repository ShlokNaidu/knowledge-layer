"""
Unified LLM Provider Interface
Supports extracting structured and unstructured data exclusively via Groq.
"""

import json
import logging

try:
    import groq
    from groq import AsyncGroq
    _GROQ_AVAILABLE = True
except ImportError:
    _GROQ_AVAILABLE = False

from config import GROQ_API_KEY, GROQ_BASE_URL
from prompts.system import SYSTEM_PROMPT

import itertools

logger = logging.getLogger("inscriptor.llm_provider")

_raw_keys = GROQ_API_KEY.split(",") if GROQ_API_KEY else []
_valid_keys = [k.strip() for k in _raw_keys if k.strip()]

if _GROQ_AVAILABLE and _valid_keys:
    if GROQ_BASE_URL:
        groq_clients = [AsyncGroq(api_key=key, base_url=GROQ_BASE_URL) for key in _valid_keys]
    else:
        groq_clients = [AsyncGroq(api_key=key) for key in _valid_keys]
    _client_pool = itertools.cycle(groq_clients)
else:
    groq_clients = []
    _client_pool = None

def count_tokens(text: str) -> int:
    try:
        import tiktoken
        enc = tiktoken.get_encoding("cl100k_base")
        base_estimate = len(enc.encode(text))
        # Empirical correction: Groq/Llama tokenizer ran ~2.27x heavier
        LLAMA_CORRECTION_FACTOR = 2.27
        return int(base_estimate * LLAMA_CORRECTION_FACTOR)
    except ImportError:
        # If tiktoken is missing, we must still apply the Llama correction factor (1.3 base * 2.27 llama ~ 2.95)
        return int(len(text.split()) * 2.95)

def _get_client() -> "AsyncGroq":
    if not _client_pool:
        raise ValueError("Groq API key not configured or groq package not installed")
    return next(_client_pool)

def _attempt_json_repair(s: str) -> str:
    """Close truncated JSON by counting open braces/brackets."""
    s = s.strip()
    if not s:
        return "{}"
    stack = []
    in_string = False
    escape = False
    for ch in s:
        if escape:
            escape = False
            continue
        if ch == '\\' and in_string:
            escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if not in_string:
            if ch in '{[':
                stack.append('}' if ch == '{' else ']')
            elif ch in '}]':
                if stack:
                    stack.pop()
    # Close any open structures
    return s + ''.join(reversed(stack))


async def generate_structured(prompt: str, provider: str, model: str, max_tokens: int = None) -> tuple[dict, dict]:
    """Generate a structured JSON response from the LLM, along with token usage."""
    if provider == "groq" or provider == "gemini": # Automatically map gemini to groq if users send legacy requests
        kwargs = {
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            "model": model,
            "response_format": {"type": "json_object"},
            "temperature": 0.1,
        }
        if max_tokens:
            kwargs["max_tokens"] = min(max_tokens, 4096)
            
        if not model:
            raise ValueError(
                "Model selection failed. Empty model passed to LLM provider."
            )
            
        # --- PRE-FLIGHT GATE ---
        try:
            from config import GROQ_MODEL_LIMITS
            
            import json as _json
            extra_payload = {k: v for k, v in kwargs.items() if k not in ("messages", "model")}
            extra_str = _json.dumps(extra_payload, default=str)
            estimated_tokens = sum(count_tokens(m.get("content", "")) for m in kwargs["messages"])
            estimated_tokens += count_tokens(extra_str)
            estimated_tokens += kwargs.get("max_tokens", 0)
            
            ceiling = GROQ_MODEL_LIMITS.get(kwargs["model"], {"tpm": 14000})["tpm"]
            safety_margin = 0.99
            
            if estimated_tokens > ceiling * safety_margin:
                logger.warning(
                    "PRE_FLIGHT_REJECT | model=%s estimated=%d ceiling=%d — truncating before send",
                    kwargs["model"], estimated_tokens, ceiling
                )
                
                # Crude truncation to budget
                target_budget = int(ceiling * safety_margin) - kwargs.get("max_tokens", 0)
                msgs = kwargs["messages"]
                while sum(count_tokens(m.get("content", "")) for m in msgs) > target_budget:
                    # truncate the last message (usually user prompt with document text)
                    content = msgs[-1].get("content", "")
                    if len(content) > 500:
                        msgs[-1]["content"] = content[:-500]
                    else:
                        break
                kwargs["messages"] = msgs
                
        except Exception as preflight_err:
            logger.warning("PRE_FLIGHT_GATE failed: %s", preflight_err)
            
        # --- DIAGNOSTIC: prompt size breakdown before sending to Groq ---
        try:
            import json as _json
            messages = kwargs.get("messages", [])
            total_chars = 0
            total_tokens = 0
            breakdown = []
            for i, msg in enumerate(messages):
                role = msg.get("role", "unknown")
                content = msg.get("content", "")
                if isinstance(content, list):
                    content = " ".join(
                        block.get("text", "") if isinstance(block, dict) else str(block)
                        for block in content
                    )
                char_len = len(content)
                tok_len = count_tokens(content)
                total_chars += char_len
                total_tokens += tok_len
                breakdown.append({
                    "index": i,
                    "role": role,
                    "chars": char_len,
                    "approx_tokens": tok_len,
                    "preview": content[:150].replace("\n", " ") + ("..." if len(content) > 150 else ""),
                })
            extra_payload = {k: v for k, v in kwargs.items() if k not in ("messages", "model")}
            extra_str = _json.dumps(extra_payload, default=str)
            extra_tokens = count_tokens(extra_str)
            logger.info(
                "PROMPT_SIZE_DEBUG | total_messages=%d | total_chars=%d | "
                "approx_total_msg_tokens=%d | approx_extra_kwargs_tokens=%d | "
                "approx_grand_total=%d",
                len(messages), total_chars, total_tokens, extra_tokens,
                total_tokens + extra_tokens,
            )
            for b in breakdown:
                logger.info(
                    "PROMPT_SIZE_DEBUG | msg[%d] role=%s chars=%d approx_tokens=%d preview=%r",
                    b["index"], b["role"], b["chars"], b["approx_tokens"], b["preview"],
                )
        except Exception as _diag_err:
            logger.warning("PROMPT_SIZE_DEBUG failed to compute: %s", _diag_err)
        # --- END DIAGNOSTIC ---

        # Failover logic: Try up to N times (where N is the number of API keys)
        max_attempts = len(groq_clients) if groq_clients else 1
        for attempt in range(max_attempts):
            client = _get_client()
            try:
                logger.info(f"GROQ REQUEST DEBUG | Model: '{kwargs.get('model')}' | kwargs keys: {list(kwargs.keys())}")
                response = await client.chat.completions.create(**kwargs)
                usage = {
                    "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                    "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                    "total_tokens": response.usage.total_tokens if response.usage else 0,
                }
                content_str = response.choices[0].message.content or ""
                
                # Check if completion was truncated at max_tokens
                finish_reason = response.choices[0].finish_reason
                if finish_reason == "length":
                    logger.warning(f"Response truncated at max_tokens={kwargs.get('max_tokens')}. Attempting JSON repair.")
                    content_str = _attempt_json_repair(content_str)
                
                if content_str.strip().startswith("```json"):
                    content_str = content_str.strip()[7:]
                elif content_str.strip().startswith("```"):
                    content_str = content_str.strip()[3:]
                if content_str.strip().endswith("```"):
                    content_str = content_str.strip()[:-3]
                
                try:
                    return json.loads(content_str.strip()), usage
                except json.JSONDecodeError:
                    # Log what was actually returned before raising
                    logger.error(f"JSONDecodeError. Raw content ({len(content_str)} chars): {content_str[:500]!r}")
                    raise
            except (groq.RateLimitError, groq.NotFoundError, groq.APIConnectionError, groq.APIStatusError) as e:
                logger.warning(f"Error {type(e).__name__} on API Key {attempt+1}/{max_attempts}: {str(e)}. Failing over to the next key in the pool...")
                if attempt == max_attempts - 1:
                    logger.error("All API keys in the round-robin pool failed!")
                    raise e # All keys exhausted
                continue
                
    else:
        raise ValueError(f"Unknown provider: {provider}")

async def generate_text(prompt: str, provider: str, model: str, max_tokens: int = None) -> tuple[str, dict]:
    """Generate an unstructured text response from the LLM, along with token usage."""
    # Resolve 'compound' pseudo-model to the actual Groq model
    if model in ["compound", "groq/compound"]:
        model = "llama-3.3-70b-versatile"
        
    if provider == "groq" or provider == "gemini":
        kwargs = {
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            "model": model,
            "temperature": 0.4,
        }
        if max_tokens:
            kwargs["max_tokens"] = max_tokens
            
        if not model:
            raise ValueError(
                "Model selection failed. Empty model passed to LLM provider."
            )
            
        # Failover logic: Try up to N times (where N is the number of API keys)
        max_attempts = len(groq_clients) if groq_clients else 1
        for attempt in range(max_attempts):
            client = _get_client()
            try:
                print(f"DEBUG GROQ REQUEST | model: '{kwargs['model']}'")
                response = await client.chat.completions.create(**kwargs)
                usage = {
                    "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                    "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                    "total_tokens": response.usage.total_tokens if response.usage else 0,
                }
                return response.choices[0].message.content, usage
            except (groq.RateLimitError, groq.NotFoundError, groq.APIConnectionError, groq.APIStatusError) as e:
                logger.warning(f"Error {type(e).__name__} on API Key {attempt+1}/{max_attempts}: {str(e)}. Failing over to the next key in the pool...")
                if attempt == max_attempts - 1:
                    logger.error("All API keys in the round-robin pool failed!")
                    raise e
                continue
        
    else:
        raise ValueError(f"Unknown provider: {provider}")
