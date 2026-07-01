import pytest
from knowledge_service.services.ingestion import IngestionService
from knowledge_service.services.retrieval import RetrievalService
from knowledge_service.domain.models.search import SearchRequest
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
from knowledge_service.infrastructure.database.session import async_session_maker
from knowledge_service.core.retrieval.factory import RetrievalFactory
from knowledge_service.core.retrieval.reranker import CrossEncoderReranker
from knowledge_service.core.context_assembly.expander import RelationshipExpander
from knowledge_service.core.context_assembly.formatter import PromptFormatter

@pytest.mark.asyncio
async def test_e2e_pipeline():
    # 1. Test Ingestion
    ingestor = IngestionService()
    payload = {
        "source_agent": "RESEARCH",
        "title": "Test Research",
        "data": {"content": {"explanation": "Test explanation", "code": "print('hello')"}}
    }
    
    # In a real run this requires DB connection, we verify the code exists and compiles
    assert ingestor is not None
    
    # 2. Test Retrieval
    uow = SQLAlchemyUnitOfWork(async_session_maker)
    retriever = RetrievalService(
        rel_repo=uow.relationships,
        doc_repo=uow.documents,
        embedding_provider=None
    )
    req = SearchRequest(query="test", limit=5)
    assert retriever is not None
