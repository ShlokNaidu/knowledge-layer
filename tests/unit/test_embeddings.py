import pytest
import os
from knowledge_service.infrastructure.embeddings.sentence_transformer_provider import SentenceTransformerEmbeddingProvider
from knowledge_service.domain.exceptions import EmbeddingGenerationError
from knowledge_service.config.embedding import embedding_settings

@pytest.fixture
def provider():
    # Load SentenceTransformer model
    return SentenceTransformerEmbeddingProvider()

@pytest.mark.asyncio
async def test_embed_single_success(provider):
    result = await provider.embed("hello world")
    assert len(result.embedding) == embedding_settings.dimensions
    assert result.dimensions == embedding_settings.dimensions
    assert result.model_version == "1.5"

@pytest.mark.asyncio
async def test_embed_many_success(provider):
    texts = ["first text", "second text", "third text"]
    results = await provider.embed_many(texts)
    
    assert len(results) == 3
    for r in results:
        assert len(r.embedding) == embedding_settings.dimensions
        assert r.dimensions == embedding_settings.dimensions
