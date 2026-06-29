import pytest
import respx
import httpx
from knowledge_service.infrastructure.embeddings.openai_provider import OpenAIEmbeddingProvider
from knowledge_service.domain.exceptions import EmbeddingGenerationError

@pytest.fixture
def provider():
    return OpenAIEmbeddingProvider(api_key="sk-test-key")

@pytest.mark.asyncio
@respx.mock
async def test_embed_single_success(provider):
    respx.post("https://api.openai.com/v1/embeddings").mock(return_value=httpx.Response(
        200,
        json={
            "object": "list",
            "data": [{"object": "embedding", "embedding": [0.1, 0.2, 0.3], "index": 0}],
            "model": "text-embedding-3-small",
            "usage": {"prompt_tokens": 8, "total_tokens": 8}
        }
    ))
    
    result = await provider.embed("hello world")
    assert result.embedding == [0.1, 0.2, 0.3]
    assert result.dimensions == 1536  # Default configured

@pytest.mark.asyncio
@respx.mock
async def test_embed_many_batching(provider):
    respx.post("https://api.openai.com/v1/embeddings").mock(return_value=httpx.Response(
        200,
        json={
            "object": "list",
            "data": [{"object": "embedding", "embedding": [0.1], "index": i} for i in range(500)],
            "model": "text-embedding-3-small",
            "usage": {"prompt_tokens": 1000, "total_tokens": 1000}
        }
    ))
    
    # Send 1000 texts, should trigger batching (batch size 500)
    texts = ["test"] * 1000
    results = await provider.embed_many(texts)
    
    assert len(results) == 1000
    assert len(respx.calls) == 2  # Should be called twice due to max_batch_size=500

@pytest.mark.asyncio
@respx.mock
async def test_embed_retry_on_rate_limit(provider):
    # First fails with 429, second succeeds
    route = respx.post("https://api.openai.com/v1/embeddings")
    route.side_effect = [
        httpx.Response(429, json={"error": {"message": "Rate limit"}}),
        httpx.Response(200, json={
            "object": "list",
            "data": [{"object": "embedding", "embedding": [0.5], "index": 0}],
            "model": "text-embedding-3-small",
            "usage": {"prompt_tokens": 1, "total_tokens": 1}
        })
    ]
    
    result = await provider.embed("retry test")
    assert result.embedding == [0.5]
    assert route.call_count == 2

@pytest.mark.asyncio
@respx.mock
async def test_embed_failure_raises_domain_exception(provider):
    respx.post("https://api.openai.com/v1/embeddings").mock(return_value=httpx.Response(
        500, json={"error": {"message": "Internal Server Error"}}
    ))
    
    with pytest.raises(EmbeddingGenerationError):
        await provider.embed("fail")
