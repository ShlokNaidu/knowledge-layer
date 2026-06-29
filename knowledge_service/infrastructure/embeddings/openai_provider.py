import asyncio
from typing import List
from openai import AsyncOpenAI
import tiktoken
from knowledge_service.domain.interfaces.embeddings import BaseEmbeddingProvider, EmbeddingResult
from knowledge_service.domain.exceptions import EmbeddingGenerationError
from knowledge_service.config.embedding import embedding_settings
from knowledge_service.infrastructure.telemetry.logging import get_logger

logger = get_logger(__name__)

class OpenAIEmbeddingProvider(BaseEmbeddingProvider):
    def __init__(self, api_key: str = None):
        key = api_key or embedding_settings.openai_api_key
        if not key:
            raise ValueError("OpenAI API key must be provided")
        self.client = AsyncOpenAI(api_key=key, max_retries=3, timeout=30.0)
        self.model_name = embedding_settings.model_name
        # Note: We simulate version tracking for standard models
        self.model_version = "1.0"
        self.dimensions = embedding_settings.dimensions
        
        try:
            self.tokenizer = tiktoken.encoding_for_model(self.model_name)
        except KeyError:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")

    async def _embed_batch(self, texts: List[str]) -> List[EmbeddingResult]:
        try:
            response = await self.client.embeddings.create(
                model=self.model_name,
                input=texts,
                dimensions=self.dimensions
            )
            
            results = []
            for i, data in enumerate(response.data):
                # Calculate tokens manually as backup, but openai returns it in usage
                tokens = len(self.tokenizer.encode(texts[i]))
                results.append(
                    EmbeddingResult(
                        embedding=data.embedding,
                        model_version=self.model_version,
                        dimensions=self.dimensions,
                        tokens_used=tokens
                    )
                )
            return results
        except Exception as e:
            logger.error("Embedding generation failed", error=str(e))
            raise EmbeddingGenerationError(f"Failed to generate embeddings: {e}") from e

    async def embed(self, text: str) -> EmbeddingResult:
        results = await self._embed_batch([text])
        return results[0]

    async def embed_many(self, texts: List[str]) -> List[EmbeddingResult]:
        # Handle batching to avoid API payload limits (e.g., max 2048 texts per request)
        max_batch_size = 500
        all_results = []
        for i in range(0, len(texts), max_batch_size):
            batch = texts[i:i + max_batch_size]
            batch_results = await self._embed_batch(batch)
            all_results.extend(batch_results)
            # Simple rate limit prevention
            if i + max_batch_size < len(texts):
                await asyncio.sleep(0.5)
        return all_results
