# Integration Validation Report

## Ingestions
- **Files Ingested**: 13
- **Failed Ingestions**: 0

## Duplicate Handling
- **Status**: 200
- **New Docs Created**: 1
- **New Chunks Created**: 2
*(Note: Duplicates might be rejected or accepted depending on implementation. MVP creates new documents since there's no unique constraint on content).*

## Database Statistics (Post-Ingest & Restart)
```json
{
  "total_documents": 14,
  "total_chunks": 222,
  "total_embeddings": 222,
  "bm25_corpus_size": 222,
  "average_chunk_size": 380,
  "embedding_provider": "SENTENCE_TRANSFORMER",
  "embedding_model": "BAAI/bge-base-en-v1.5",
  "embedding_dimensions": 768,
  "device": "cpu",
  "reranker_model": "NOT_LOADED",
  "uptime": "RUNNING",
  "version": "1.0.0",
  "build_timestamp": "2026-06-30T11:44:41.374102+00:00",
  "git_commit": "dev-local"
}
```

## Retrieval Queries

### Query: What is the AI employment report about?
- **Dense Candidates**: 10
- **Sparse Candidates**: 10
- **Reranked Candidates**: 10
- **Cold Latency**: 10576.01 ms
- **Warm Latency**: 2768.04 ms
- **Consistency**: 🔴 FAIL

### Query: Show the implementation for vector search
- **Dense Candidates**: 10
- **Sparse Candidates**: 10
- **Reranked Candidates**: 10
- **Cold Latency**: 3129.38 ms
- **Warm Latency**: 2957.07 ms
- **Consistency**: 🔴 FAIL

### Query: Summarize the uploaded document
- **Dense Candidates**: 10
- **Sparse Candidates**: 10
- **Reranked Candidates**: 10
- **Cold Latency**: 2875.64 ms
- **Warm Latency**: 2877.33 ms
- **Consistency**: 🔴 FAIL

### Query: What charts were generated?
- **Dense Candidates**: 10
- **Sparse Candidates**: 10
- **Reranked Candidates**: 10
- **Cold Latency**: 2820.79 ms
- **Warm Latency**: 2942.35 ms
- **Consistency**: 🔴 FAIL

### Query: Give me the code and research behind this recommendation.
- **Dense Candidates**: 10
- **Sparse Candidates**: 10
- **Reranked Candidates**: 10
- **Cold Latency**: 3045.77 ms
- **Warm Latency**: 2980.16 ms
- **Consistency**: 🔴 FAIL

