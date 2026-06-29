import pytest
import uuid
from knowledge_service.domain.models.document import Document
from knowledge_service.domain.models.chunk import Chunk
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
from knowledge_service.infrastructure.vector_store.pgvector_store import PgVectorStore
from knowledge_service.infrastructure.database.session import async_session_maker

@pytest.fixture
def vector_store():
    return PgVectorStore(async_session_maker)

@pytest.mark.asyncio
async def test_vector_store_similarity_search(uow: SQLAlchemyUnitOfWork, vector_store: PgVectorStore):
    doc_id = uuid.uuid4()
    doc = Document(
        id=doc_id,
        source_agent_id=uuid.uuid4(),
        document_type="text",
        raw_content={},
        normalized_content={},
        markdown_content="Search doc",
        metadata={}
    )
    
    # We will create two chunks and two embeddings
    chunk1_id = uuid.uuid4()
    chunk1 = Chunk(id=chunk1_id, document_id=doc_id, chunk_text="A dog", chunk_index=0)
    
    chunk2_id = uuid.uuid4()
    chunk2 = Chunk(id=chunk2_id, document_id=doc_id, chunk_text="A car", chunk_index=1)
    
    async with uow:
        await uow.documents.bulk_insert([doc])
        await uow.chunks.bulk_insert([chunk1, chunk2])
        await uow.commit()

    # Insert vectors using the Vector Store
    v1 = [1.0, 0.0] + [0.0] * 1534  # Dog vector
    v2 = [0.0, 1.0] + [0.0] * 1534  # Car vector
    
    await vector_store.insert_vectors([
        {"chunk_id": chunk1_id, "embedding": v1, "metadata": {"provider": "test"}},
        {"chunk_id": chunk2_id, "embedding": v2, "metadata": {"provider": "test"}},
    ])
    
    # Search for dog-like vector
    query_vector = [0.9, 0.1] + [0.0] * 1534
    results = await vector_store.similarity_search(query_vector, top_k=2)
    
    assert len(results) == 2
    # chunk1 should be first because it is closer to [1.0, 0.0] than [0.0, 1.0]
    assert results[0].chunk.id == chunk1_id
    assert results[1].chunk.id == chunk2_id
    
    # Test batch search
    batch_results = await vector_store.batch_similarity_search([
        [0.9, 0.1] + [0.0] * 1534,
        [0.1, 0.9] + [0.0] * 1534
    ], top_k=1)
    
    assert len(batch_results) == 2
    assert batch_results[0][0].chunk.id == chunk1_id
    assert batch_results[1][0].chunk.id == chunk2_id
    
    # Test update
    new_v1 = [0.0, 0.0] + [0.0] * 1534
    await vector_store.update_embedding(chunk1_id, new_v1)
    
    # Test delete
    await vector_store.delete_vector(chunk1_id)
    # The chunk1 embedding should be gone
    results_after_delete = await vector_store.similarity_search(v1, top_k=2)
    assert len(results_after_delete) == 1
    assert results_after_delete[0].chunk.id == chunk2_id
