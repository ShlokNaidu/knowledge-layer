# Operations Guide & Runbook

This document outlines how to safely operate, deploy, and recover the Knowledge Service.

## 1. Startup Sequence
1. Ensure PostgreSQL is running.
2. Start the application: `uvicorn knowledge_service.api.main:app --host 0.0.0.0 --port 8000`
3. On startup, the `SentenceTransformer` embedding model and `BM25IndexManager` will automatically load. First-run downloads the weights.

## 2. Required Environment Variables
- `DATABASE_URL`: e.g. `postgresql+asyncpg://user:pass@localhost:5432/knowledge`
- `EMBEDDING_MODEL`: Optional. Defaults to `BAAI/bge-base-en-v1.5`.
- `EMBEDDING_DIMENSIONS`: Optional. Defaults to `768`.

## 3. PostgreSQL & pgvector Setup
The database must have the `pgvector` extension installed.
```sql
CREATE EXTENSION IF NOT EXISTS vector;
```
Ensure index types `hnsw` or `ivfflat` are applied to the `embedding` column for performance.

## 4. BM25 Initialization
The BM25 model runs entirely in-memory (`rank-bm25`). It loads automatically on application startup. If you ingest large datasets via CLI bypassing the app, you must manually trigger a rebuild:
```bash
python knowledge_service/cli/main.py reindex
```

## 5. Model Configurations
- **Embeddings**: Local `SentenceTransformer` backend using configured model (default `BAAI/bge-base-en-v1.5`). Model loads onto CUDA -> MPS -> CPU automatically.
- **Reranker**: `BAAI/bge-reranker-base`. Weights download automatically on first run via `sentence-transformers`.

## 6. Troubleshooting & Recovery Procedures

**Issue: Out of Memory (OOM) during Retrieval**
- **Cause**: Graph expansion blew up because limits were bypassed, or BM25 index is too large for RAM.
- **Fix**: Check `max_nodes` in `RelationshipExpander` is strictly 20. Add more RAM if BM25 corpus > 5M chunks.

**Issue: High Latency (>1s) per Query**
- **Cause**: Cross-Encoder is running on CPU instead of GPU.
- **Fix**: Ensure PyTorch has CUDA enabled. The reranker requires hardware acceleration for strict latency SLAs.

**Issue: BM25 Drift**
- **Cause**: Background trigger failed to fire.
- **Fix**: Run `python knowledge_service/cli/main.py reindex` to manually align the RAM index with the DB.

**Issue: Database Locking during Ingestion**
- **Cause**: Large payloads blocking transactions.
- **Fix**: Ensure batch sizes to `bulk_insert` do not exceed 5,000 chunks.
