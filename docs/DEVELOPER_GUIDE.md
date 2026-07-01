# Developer Guide

Welcome to the Knowledge Service. This document will guide you through the architecture, testing, and extension points of the system.

## Project Structure
- `knowledge_service/api/`: FastAPI routing and request models.
- `knowledge_service/application/adapters/`: Normalizes raw Agent JSON into Domain models.
- `knowledge_service/core/`: Contains Chunking, Context Assembly, and Retrieval Orchestration.
- `knowledge_service/domain/`: Enterprise Models, Enums, and Repository Interfaces.
- `knowledge_service/infrastructure/`: Concrete Repositories, UOW, PgVector, and SentenceTransformer integrations.
- `knowledge_service/services/`: The high-level Orchestrators (`IngestionService` and `RetrievalService`).

## How Ingestion Works
The `IngestionService` intercepts a JSON payload, routes it through an `Adapter` to create a `KnowledgeDocument`, chunks it via a `Chunker`, sends text to SentenceTransformers for local embedding generation, and persists everything atomically using a `SQLAlchemyUnitOfWork`. BM25 is updated asynchronously.

## How Retrieval Works
The `RetrievalService` accepts a `SearchRequest`. It parses semantic intent and metadata filters. It queries `PgVector` (Dense) and `rank-bm25` (Sparse) concurrently. Results are merged via Hybrid RRF, reranked by `BAAI/bge-reranker-base`, expanded by graph depth=2, and injected into a prompt format.

## Extending the System

### Adding a New Adapter
1. Create `new_agent_adapter.py` in `application/adapters/`.
2. Inherit from `BaseAdapter`. Implement `adapt()`.
3. Add it to the `adapters` dictionary in `IngestionService.__init__`.
4. Update `AgentType` Enum.

### Adding a New Chunker
1. Create `new_chunker.py` in `core/chunking/strategies/`.
2. Inherit from `BaseChunker`.
3. Add it to `ChunkFactory`.
4. Update `ChunkingStrategy` Enum.

### Adding a New Retrieval Strategy
1. Create `new_retriever.py` in `core/retrieval/retrievers/`.
2. Inherit from `BaseRetriever`.
3. Add it to `RetrievalFactory`.
4. Update `RetrievalStrategy` Enum.

## Testing & Benchmarking
- **Tests**: Run `pytest tests/validation/` to execute integration tests.
- **Benchmarks**: Run `python tests/benchmarks/benchmark.py` to test latency bottlenecks.
- **Evaluation**: Run `python tests/evaluation/evaluator.py` to regenerate `artifacts/retrieval_metrics.json`.
