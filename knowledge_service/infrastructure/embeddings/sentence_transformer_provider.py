import asyncio
from typing import List
from knowledge_service.domain.interfaces.embeddings import BaseEmbeddingProvider, EmbeddingResult
from knowledge_service.domain.exceptions import EmbeddingGenerationError
from knowledge_service.config.embedding import embedding_settings
from knowledge_service.infrastructure.telemetry.logging import get_logger
from knowledge_service.core.models.model_manager import LocalModelManager

logger = get_logger(__name__)

class SentenceTransformerEmbeddingProvider(BaseEmbeddingProvider):
    def __init__(self, model_name: str = None):
        self.model_name = model_name or embedding_settings.model_name
        self.dimensions = embedding_settings.dimensions
        self.model_version = "1.5"

    @property
    def device(self) -> str:
        return LocalModelManager().device

    async def embed(self, text: str) -> EmbeddingResult:
        results = await self.embed_many([text])
        return results[0]

    async def embed_many(self, texts: List[str], batch_size: int = 32) -> List[EmbeddingResult]:
        try:
            manager = LocalModelManager()
            model = await manager.get_embedding_model()
            
            results = []
            
            for i in range(0, len(texts), batch_size):
                batch_texts = texts[i:i+batch_size]
                
                # Run the synchronous encode function in an executor to avoid blocking the event loop
                embeddings = await asyncio.to_thread(
                    model.encode,
                    batch_texts,
                    batch_size=batch_size,
                    normalize_embeddings=True,
                    convert_to_numpy=True,
                    show_progress_bar=False
                )
                
                for emb in embeddings:
                    results.append(
                        EmbeddingResult(
                            embedding=emb.tolist(),
                            model_version=self.model_version,
                            dimensions=self.dimensions,
                            tokens_used=0
                        )
                    )
            return results
        except Exception as e:
            logger.error("SentenceTransformer generation failed", error=str(e))
            raise EmbeddingGenerationError(f"Failed to generate embeddings: {e}") from e
