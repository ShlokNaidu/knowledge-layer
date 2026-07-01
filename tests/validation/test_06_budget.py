import pytest
import uuid
from knowledge_service.core.context_assembly.budget import ContextBudgetManager
from knowledge_service.domain.models.search import SearchResult
from knowledge_service.domain.models.chunk import Chunk
from knowledge_service.domain.models.document import KnowledgeDocument
from knowledge_service.domain.models.enums import RetrievalStrategy, AgentType, DocumentType, ChunkingStrategy

def _mock_result(text_len: int) -> SearchResult:
    return SearchResult(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        knowledge_id=uuid.uuid4(),
        chunk=Chunk(
            id=uuid.uuid4(),
            document_id=uuid.uuid4(),
            chunk_text="A" * text_len,
            chunk_index=0,
            metadata={}
        ),
        originating_document=KnowledgeDocument(
            knowledge_id=uuid.uuid4(),
            source_agent=AgentType.RESEARCH,
            document_type=DocumentType.REPORT,
            title="Test",
            raw_content={},
            searchable_content="",
            metadata={},
            chunking_strategy=ChunkingStrategy.MARKDOWN
        ),
        similarity_score=0.9,
        retrieval_strategy=RetrievalStrategy.HYBRID,
        latency_ms=10.0,
        ranking_position=1
    )

def test_06_budget_manager_truncation():
    # 4000 characters ~= 1000 tokens
    res1 = _mock_result(4000)
    res2 = _mock_result(4000)
    res3 = _mock_result(4000)
    
    # 2048 token limit
    manager = ContextBudgetManager(max_tokens=2048)
    results = manager.trim([res1, res2, res3])
    
    # Should only keep the first 2 (2000 tokens)
    assert len(results) == 2
    assert results[0].chunk_id == res1.chunk_id
    assert results[1].chunk_id == res2.chunk_id

def test_06_budget_manager_no_overflow():
    # Verify exact limits
    manager = ContextBudgetManager(max_tokens=1024)
    # 5000 chars ~= 1250 tokens
    res1 = _mock_result(5000)
    results = manager.trim([res1])
    assert len(results) == 0 # Exceeds budget entirely
