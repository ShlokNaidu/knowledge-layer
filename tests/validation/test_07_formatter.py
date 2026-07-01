import pytest
import uuid
from knowledge_service.core.context_assembly.formatter import PromptFormatter
from knowledge_service.domain.models.search import SearchResult
from knowledge_service.domain.models.chunk import Chunk
from knowledge_service.domain.models.document import KnowledgeDocument
from knowledge_service.domain.models.enums import RetrievalStrategy, AgentType, DocumentType, ChunkingStrategy

def test_07_formatter_preserves_markdown():
    res1 = SearchResult(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        knowledge_id=uuid.uuid4(),
        chunk=Chunk(
            id=uuid.uuid4(),
            document_id=uuid.uuid4(),
            chunk_text="# Heading 1\nSome **bold** text and `inline code`.",
            chunk_index=0,
            metadata={}
        ),
        originating_document=KnowledgeDocument(
            knowledge_id=uuid.uuid4(),
            source_agent=AgentType.RESEARCH,
            document_type=DocumentType.REPORT,
            title="My Test Doc",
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
    
    formatter = PromptFormatter()
    prompt = formatter.format([res1])
    
    assert "### [Source 1] Document: My Test Doc" in prompt
    assert "# Heading 1" in prompt
    assert "**bold**" in prompt
    
def test_07_formatter_deterministic_ordering():
    # Execute the same results multiple times and assert exact identical strings
    # (assuming results are pre-sorted by ContextAssembler)
    formatter = PromptFormatter()
    res1 = SearchResult(
        chunk_id=uuid.uuid4(), document_id=uuid.uuid4(), knowledge_id=uuid.uuid4(),
        chunk=Chunk(id=uuid.uuid4(), document_id=uuid.uuid4(), chunk_text="A", chunk_index=0, metadata={}),
        originating_document=KnowledgeDocument(
            knowledge_id=uuid.uuid4(), source_agent=AgentType.RESEARCH, document_type=DocumentType.REPORT,
            title="Doc A", raw_content={}, searchable_content="", metadata={}, chunking_strategy=ChunkingStrategy.MARKDOWN
        ),
        similarity_score=0.9, retrieval_strategy=RetrievalStrategy.HYBRID, latency_ms=10.0, ranking_position=1
    )
    
    prompt1 = formatter.format([res1])
    prompt2 = formatter.format([res1])
    
    assert prompt1 == prompt2
