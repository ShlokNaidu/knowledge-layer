from abc import ABC, abstractmethod
from typing import AsyncGenerator, Dict, Any, List

class BaseLLMProvider(ABC):
    """
    Interface for LLM Providers to completely decouple the ChatService from Groq.
    """
    @abstractmethod
    async def generate_stream(
        self, 
        prompt: str,
        system_instruction: str = "",
        model: str = "llama-3.1-8b-instant"
    ) -> AsyncGenerator[str, None]:
        """
        Yields text tokens as they are generated.
        """
        ...
        
    @abstractmethod
    async def generate(
        self, 
        prompt: str,
        system_instruction: str = "",
        model: str = "llama-3.1-8b-instant"
    ) -> str:
        """
        Returns the complete generated response.
        """
        ...
