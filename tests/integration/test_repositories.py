import pytest
import uuid
from knowledge_service.domain.models.document import Document
from knowledge_service.config.embedding import embedding_settings
from knowledge_service.domain.models.chunk import Chunk, Embedding
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork

@pytest.mark.asyncio
async def test_document_crud_and_cascade(uow: SQLAlchemyUnitOfWork):
    doc_id = uuid.uuid4()
    agent_id = uuid.uuid4()
    
    doc = Document(
        id=doc_id,
        source_agent_id=agent_id,
        document_type="text",
        raw_content={"text": "Hello world"},
        normalized_content={"text": "hello world"},
        markdown_content="Hello world",
        metadata={"title": "Test Doc"}
    )
    
    async with uow:
        # Create
        await uow.documents.bulk_insert([doc])
        await uow.commit()
        
    async with uow:
        # Read
        fetched = await uow.documents.get(doc_id)
        assert fetched is not None
        assert fetched.id == doc_id
        assert fetched.metadata["title"] == "Test Doc"
        
        # Add Chunk and Embedding
        chunk_id = uuid.uuid4()
        chunk = Chunk(
            id=chunk_id,
            document_id=doc_id,
            chunk_text="Hello world",
            chunk_index=0,
            section_title="Intro",
            metadata={}
        )
        await uow.chunks.bulk_insert([chunk])
        
        embedding_id = uuid.uuid4()
        emb = Embedding(
            id=embedding_id,
            chunk_id=chunk_id,
            embedding=[0.1] * embedding_settings.dimensions,
            provider="sentence_transformers",
            model_name="BAAI/bge-base-en-v1.5",
            model_version="1.5",
            embedding_dimensions=embedding_settings.dimensions
        )
        await uow.embeddings.bulk_insert([emb])
        await uow.commit()

    async with uow:
        # Test Cascade Delete
        await uow.documents.delete_document_cascade(doc_id)
        await uow.commit()
        
    async with uow:
        assert await uow.documents.get(doc_id) is None
        assert len(await uow.chunks.get_by_document(doc_id)) == 0
        assert await uow.embeddings.get_by_chunk(chunk_id) is None

@pytest.mark.asyncio
async def test_uow_rollback(uow: SQLAlchemyUnitOfWork):
    doc_id = uuid.uuid4()
    doc = Document(
        id=doc_id,
        source_agent_id=uuid.uuid4(),
        document_type="text",
        raw_content={"text": "Fail test"},
        normalized_content={"text": "fail test"},
        markdown_content="Fail test",
        metadata={}
    )
    
    try:
        async with uow:
            await uow.documents.bulk_insert([doc])
            # Simulate failure
            raise ValueError("Intentional Failure")
    except ValueError:
        pass
        
    async with uow:
        # Should be rolled back
        assert await uow.documents.get(doc_id) is None
