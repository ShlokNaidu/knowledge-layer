import asyncio
from knowledge_service.infrastructure.embeddings.sentence_transformer_provider import SentenceTransformerEmbeddingProvider
from knowledge_service.config.embedding import embedding_settings

async def main():
    print(f"Testing {embedding_settings.model_name}...")
    provider = SentenceTransformerEmbeddingProvider()
    print(f"Device: {provider.device}")
    
    print("Testing single embed...")
    res1 = await provider.embed("hello world")
    print(f"Dimensions: {res1.dimensions}, Vector Length: {len(res1.embedding)}")
    assert len(res1.embedding) == embedding_settings.dimensions
    
    print("Testing embed_many...")
    texts = ["apple", "banana", "orange", "grape", "melon"]
    res_many = await provider.embed_many(texts)
    print(f"Generated {len(res_many)} vectors.")
    for r in res_many:
        assert len(r.embedding) == embedding_settings.dimensions
        
    print("SUCCESS: Local embeddings generated correctly!")

if __name__ == "__main__":
    asyncio.run(main())
