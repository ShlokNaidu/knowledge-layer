import asyncio
import time
import torch
import gc
from typing import Optional, Any, Dict
from knowledge_service.infrastructure.telemetry.logging import get_logger
from knowledge_service.config.retrieval import retrieval_settings
from knowledge_service.config.embedding import embedding_settings

logger = get_logger(__name__)

class LocalModelManager:
    """
    Unified, async-safe, singleton model lifecycle manager for all local ML models.
    Guarantees only exactly one instantiation per model.
    """
    _instance = None
    _init_lock = asyncio.Lock()

    def __new__(cls):
        if cls._instance is None:
            # We don't await the lock here because __new__ is synchronous, 
            # but we will only create the manager once at module/app level anyway.
            cls._instance = super(LocalModelManager, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if not getattr(self, "_initialized", False):
            self._embedding_model = None
            self._reranker_model = None
            
            # Using asyncio locks for async-safe lazy initialization
            self._embedding_lock = asyncio.Lock()
            self._reranker_lock = asyncio.Lock()
            
            # Determine best device
            if torch.cuda.is_available():
                self._device = "cuda"
            elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                self._device = "mps"
            else:
                self._device = "cpu"
                
            self._initialized = True

    @property
    def device(self) -> str:
        return self._device

    async def get_embedding_model(self) -> Any:
        """Get the embedding model (lazy loads if necessary)."""
        if self._embedding_model is not None:
            logger.info("Reusing cached Embedding model", instance_id=id(self._embedding_model))
            return self._embedding_model

        async with self._embedding_lock:
            # Double checked locking
            if self._embedding_model is not None:
                logger.info("Reusing cached Embedding model", instance_id=id(self._embedding_model))
                return self._embedding_model

            logger.info("Loading Embedding model...", model_name=embedding_settings.model_name)
            start_time = time.perf_counter()

            # Execute blocking model load in threadpool
            def _load():
                from sentence_transformers import SentenceTransformer
                return SentenceTransformer(embedding_settings.model_name, device=self._device)

            self._embedding_model = await asyncio.to_thread(_load)
            elapsed = time.perf_counter() - start_time
            
            logger.info(
                f"Embedding model ready in {elapsed:.3f} s",
                device=self._device,
                instance_id=id(self._embedding_model)
            )
            return self._embedding_model

    async def get_reranker_model(self) -> Any:
        """Get the reranker model (lazy loads if necessary)."""
        if self._reranker_model is not None:
            logger.info("Reusing cached CrossEncoder model", instance_id=id(self._reranker_model))
            return self._reranker_model

        async with self._reranker_lock:
            # Double checked locking
            if self._reranker_model is not None:
                logger.info("Reusing cached CrossEncoder model", instance_id=id(self._reranker_model))
                return self._reranker_model

            # Hardcoding for MVP, but should come from settings
            model_name = "BAAI/bge-reranker-base"
            logger.info("Loading CrossEncoder model...", model_name=model_name)
            start_time = time.perf_counter()

            def _load():
                from sentence_transformers import CrossEncoder
                return CrossEncoder(model_name, device=self._device)

            self._reranker_model = await asyncio.to_thread(_load)
            elapsed = time.perf_counter() - start_time
            
            logger.info(
                f"CrossEncoder ready in {elapsed:.3f} s",
                device=self._device,
                instance_id=id(self._reranker_model)
            )
            return self._reranker_model

    async def preload(self):
        """Preload models based on configuration at startup."""
        logger.info("Executing model preload logic...")
        
        if embedding_settings.embedding_preload:
            await self.get_embedding_model()
            
        if retrieval_settings.reranker_preload:
            await self.get_reranker_model()

    async def shutdown(self):
        """Cleanup models and release memory."""
        logger.info("Executing model shutdown logic...")
        
        async with self._embedding_lock:
            if self._embedding_model is not None:
                del self._embedding_model
                self._embedding_model = None
                
        async with self._reranker_lock:
            if self._reranker_model is not None:
                del self._reranker_model
                self._reranker_model = None
                
        # Force garbage collection
        if self._device == "cuda" and torch.cuda.is_available():
            torch.cuda.empty_cache()
        gc.collect()
        logger.info("Models unloaded and memory cleaned.")

    def get_health_status(self) -> Dict[str, Any]:
        """Return runtime state of models."""
        return {
            "reranker": {
                "loaded": self._reranker_model is not None,
                "model": "BAAI/bge-reranker-base",
                "device": self._device,
                "preloaded": retrieval_settings.reranker_preload,
                "instance_id": id(self._reranker_model) if self._reranker_model else None
            },
            "embedding": {
                "loaded": self._embedding_model is not None,
                "model": embedding_settings.model_name,
                "device": self._device,
                "preloaded": embedding_settings.embedding_preload,
                "instance_id": id(self._embedding_model) if self._embedding_model else None
            }
        }
