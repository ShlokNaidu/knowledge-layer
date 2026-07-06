from typing import AsyncGenerator
from .base_provider import BaseLLMProvider
from .prompt_builder import PromptBuilder

class AnswerGenerator:
    """
    Manages answer generation orchestration, streaming, retry logic, 
    and citation injection. Decouples prompt building from the LLM execution.
    """
    def __init__(self, provider: BaseLLMProvider):
        self.provider = provider
        self.prompt_builder = PromptBuilder()
        
    async def generate_answer_stream(self, query: str, context: str, template: str, history: list) -> AsyncGenerator[str, None]:
        """
        Orchestrates the streaming generation of an answer.
        """
        system_instruction = self.prompt_builder.build_system_prompt(template, context)
        user_prompt = self.prompt_builder.build_user_prompt(query, history)
        
        try:
            async for token in self.provider.generate_stream(
                prompt=user_prompt,
                system_instruction=system_instruction
            ):
                yield token
        except Exception as e:
            # Yield error token instead of breaking SSE abruptly
            yield f"\n\n[LLM Error: {str(e)}]"
