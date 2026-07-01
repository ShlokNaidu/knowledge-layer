import pytest
import uuid
from knowledge_service.domain.models.document import Document
from knowledge_service.domain.models.chunk import Chunk
from knowledge_service.config.embedding import embedding_settings
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
from knowledge_service.infrastructure.vector_store.pgvector_store import PgVectorStore
from knowledge_service.infrastructure.database.session import async_session_maker

@pytest.fixture
def vector_store():
    return PgVectorStore(async_session_maker)

def make_doc_and_chunk(uow, title, text):
    doc_id = uuid.uuid4()
    chunk_id = uuid.uuid4()
    doc = Document(
        id=doc_id,
        source_agent_id=uuid.uuid4(),
        document_type="text",
        raw_content={},
        normalized_content={},
        markdown_content=text,
        metadata={"title": title}
    )
    chunk = Chunk(
        id=chunk_id,
        document_id=doc_id,
        chunk_text=text,
        chunk_index=0,
        metadata={"title": title}
    )
    return doc, chunk

@pytest.mark.asyncio
async def test_retrieval_quality_smoke(uow: SQLAlchemyUnitOfWork, vector_store: PgVectorStore):
    # Deterministic Synthetic Dataset
    topics = [
        ("PostgreSQL", "PostgreSQL is a powerful, open source object-relational database system.", [0.9, 0.0, 0.0, 0.0, 0.0]),
        ("Redis", "Redis is an in-memory data structure store, used as a distributed, in-memory key-value database.", [0.0, 0.9, 0.0, 0.0, 0.0]),
        ("Kubernetes", "Kubernetes is an open-source container orchestration system for automating software deployment.", [0.0, 0.0, 0.9, 0.0, 0.0]),
        ("FastAPI", "FastAPI is a modern, fast (high-performance), web framework for building APIs with Python 3.8+.", [0.0, 0.0, 0.0, 0.9, 0.0]),
        ("Docker", "Docker is a set of platform as a service products that use OS-level virtualization to deliver software in packages called containers.", [0.0, 0.0, 0.0, 0.0, 0.9])
    ]
    
    docs = []
    chunks = []
    vectors = []
    
    for title, text, vec_base in topics:
        doc, chunk = make_doc_and_chunk(uow, title, text)
        docs.append(doc)
        chunks.append(chunk)
        
        # pad vector to configured dimensions
        full_vec = vec_base + [0.0] * (embedding_settings.dimensions - len(vec_base))
        vectors.append({
            "chunk_id": chunk.id,
            "embedding": full_vec,
            "metadata": {"title": title}
        })
        
    async with uow:
        await uow.documents.bulk_insert(docs)
        await uow.chunks.bulk_insert(chunks)
        await uow.commit()
        
    await vector_store.insert_vectors(vectors)
    
    # Query for Kubernetes (query vector close to [0.0, 0.0, 0.9, 0.0, 0.0])
    q_vec = [0.0, 0.0, 0.8, 0.0, 0.0] + [0.0] * (embedding_settings.dimensions - 5)
    
    results = await vector_store.similarity_search(q_vec, top_k=2)
    
    # The first result should be Kubernetes
    assert results[0].chunk.metadata["title"] == "Kubernetes"
    assert "container orchestration" in results[0].chunk.chunk_text
