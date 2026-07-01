import os
import json
import pytest

from knowledge_service.application.adapters.code_adapter import CodeAdapter
from knowledge_service.application.adapters.document_analysis_adapter import DocumentAnalysisAdapter
from knowledge_service.application.adapters.research_adapter import ResearchAdapter
from knowledge_service.application.adapters.document_generator_adapter import DocumentGeneratorAdapter
from knowledge_service.application.adapters.visualization_adapter import VisualizationAdapter

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "..", "fixtures")

@pytest.fixture
def load_fixture():
    def _load(agent_dir, filename):
        path = os.path.join(FIXTURES_DIR, agent_dir, filename)
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return _load

def test_code_adapter(load_fixture):
    adapter = CodeAdapter()
    for f in os.listdir(os.path.join(FIXTURES_DIR, "code")):
        if f.endswith('.json'):
            payload = load_fixture("code", f)
            doc = adapter.adapt(payload)
            assert doc.knowledge_id is not None
            assert doc.source_agent == "CODE"
            assert doc.searchable_content is not None
            assert doc.chunking_strategy == "CODE"
            
def test_document_analysis_adapter(load_fixture):
    adapter = DocumentAnalysisAdapter()
    for f in os.listdir(os.path.join(FIXTURES_DIR, "document_analysis")):
        if f.endswith('.json'):
            payload = load_fixture("document_analysis", f)
            doc = adapter.adapt(payload)
            assert doc.knowledge_id is not None
            assert doc.source_agent == "DOCUMENT_ANALYSIS"
            assert doc.searchable_content is not None
            assert doc.chunking_strategy == "TABLE"
            assert doc.document_type == "TABLE"

def test_research_adapter(load_fixture):
    adapter = ResearchAdapter()
    for f in os.listdir(os.path.join(FIXTURES_DIR, "research")):
        if f.endswith('.json'):
            payload = load_fixture("research", f)
            doc = adapter.adapt(payload)
            assert doc.knowledge_id is not None
            assert doc.source_agent == "RESEARCH"
            assert doc.searchable_content is not None
            assert doc.chunking_strategy == "MARKDOWN"

def test_document_generator_adapter(load_fixture):
    adapter = DocumentGeneratorAdapter()
    for f in os.listdir(os.path.join(FIXTURES_DIR, "document_generator")):
        if f.endswith('.json'):
            payload = load_fixture("document_generator", f)
            doc = adapter.adapt(payload)
            assert doc.knowledge_id is not None
            assert doc.source_agent == "DOCUMENT_GENERATOR"
            assert doc.searchable_content is not None
            assert doc.chunking_strategy == "RECURSIVE"

def test_visualization_adapter(load_fixture):
    adapter = VisualizationAdapter()
    for f in os.listdir(os.path.join(FIXTURES_DIR, "visualization")):
        if f.endswith('.json'):
            payload = load_fixture("visualization", f)
            doc = adapter.adapt(payload)
            assert doc.knowledge_id is not None
            assert doc.source_agent == "VISUALIZATION"
            assert doc.searchable_content is not None
            assert doc.chunking_strategy == "CUSTOM"
