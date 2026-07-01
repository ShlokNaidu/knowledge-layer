import logging
from typing import Callable, AsyncGenerator
from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession
from knowledge_service.config.database import db_settings
from knowledge_service.infrastructure.database.session import async_session_maker, get_db_session
from knowledge_service.domain.interfaces.uow import UnitOfWork
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
from knowledge_service.domain.interfaces.vector_store import VectorStoreInterface
from knowledge_service.infrastructure.vector_store.pgvector_store import PgVectorStore
from knowledge_service.domain.interfaces.embeddings import BaseEmbeddingProvider
from knowledge_service.infrastructure.embeddings.sentence_transformer_provider import SentenceTransformerEmbeddingProvider

logger = logging.getLogger(__name__)

class Container:
    def __init__(self):
        self.providers = {}

    def register(self, interface, implementation):
        self.providers[interface] = implementation

    def resolve(self, interface):
        if interface not in self.providers:
            raise KeyError(f"No provider registered for {interface}")
        
        provider = self.providers[interface]
        if callable(provider) and not isinstance(provider, type):
            return provider()
        return provider

container = Container()

# Register Dependencies
container.register(
    UnitOfWork, 
    lambda: SQLAlchemyUnitOfWork(async_session_maker)
)
container.register(
    VectorStoreInterface, 
    lambda: PgVectorStore(async_session_maker)
)
# We can lazy load or instantiate immediately if api key is provided via env vars.
# We'll use a lambda for lazy instantiation
container.register(
    BaseEmbeddingProvider, 
    lambda: SentenceTransformerEmbeddingProvider()
)
