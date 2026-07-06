import logging
from typing import AsyncGenerator
from groq import AsyncGroq
import groq
from .base_provider import BaseLLMProvider
from .key_manager import KeyManager

logger = logging.getLogger(__name__)

class GroqProvider(BaseLLMProvider):
    """
    Implements BaseLLMProvider using the official Groq SDK.
    """
    def __init__(self, key_manager: KeyManager):
        self.key_manager = key_manager
        
    async def _get_client(self) -> tuple[AsyncGroq, str]:
        key_data = self.key_manager.get_next_key()
        client = AsyncGroq(api_key=key_data["value"])
        return client, key_data["id"]

    async def generate_stream(
        self, 
        prompt: str,
        system_instruction: str = "",
        model: str = "llama-3.3-70b-versatile"
    ) -> AsyncGenerator[str, None]:
        max_retries = 3
        for attempt in range(max_retries):
            client, key_id = await self._get_client()
            try:
                messages = []
                if system_instruction:
                    messages.append({"role": "system", "content": system_instruction})
                messages.append({"role": "user", "content": prompt})
                
                stream = await client.chat.completions.create(
                    messages=messages,
                    model=model,
                    stream=True
                )
                
                async for chunk in stream:
                    content = chunk.choices[0].delta.content
                    if content:
                        yield content
                return # Success
                
            except groq.RateLimitError as e:
                self.key_manager.report_failure(key_id, is_rate_limit=True)
                if attempt == max_retries - 1:
                    raise e
            except Exception as e:
                self.key_manager.report_failure(key_id, is_rate_limit=False)
                logger.error(f"[GroqProvider] Error with key {key_id}: {str(e)}")
                if attempt == max_retries - 1:
                    raise e

    async def generate(
        self, 
        prompt: str,
        system_instruction: str = "",
        model: str = "llama-3.3-70b-versatile"
    ) -> str:
        max_retries = 3
        for attempt in range(max_retries):
            client, key_id = await self._get_client()
            try:
                messages = []
                if system_instruction:
                    messages.append({"role": "system", "content": system_instruction})
                messages.append({"role": "user", "content": prompt})
                
                response = await client.chat.completions.create(
                    messages=messages,
                    model=model,
                    stream=False
                )
                return response.choices[0].message.content
                
            except groq.RateLimitError as e:
                self.key_manager.report_failure(key_id, is_rate_limit=True)
                if attempt == max_retries - 1:
                    raise e
            except Exception as e:
                self.key_manager.report_failure(key_id, is_rate_limit=False)
                logger.error(f"[GroqProvider] Error with key {key_id}: {str(e)}")
                if attempt == max_retries - 1:
                    raise e
