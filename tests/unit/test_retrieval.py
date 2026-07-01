from knowledge_service.core.retrieval.rewriter import QueryRewriter
from knowledge_service.core.retrieval.parser import QueryParser

def test_query_rewriter():
    rewriter = QueryRewriter()
    res = rewriter.rewrite("redis auth")
    assert "persistence storage cache" in res
    assert "authentication authorization security" in res

def test_query_parser():
    parser = QueryParser()
    payload = {
        "query": "redis",
        "filters": {"source_agent": "CODE"},
        "limit": 5,
        "strategy": "DENSE"
    }
    context = parser.parse(payload)
    assert context.raw_query == "redis"
    assert "persistence storage cache" in context.semantic_query
    assert context.filters.source_agent == "CODE"
    assert context.limit == 5
    assert context.strategy == "DENSE"
