# Document Intelligence Service - Verification Report

**Verdict:** ❌ NOT PRODUCTION READY

## Production Readiness Checklist

| Condition | Status |
|---|---|
| Implemented | ✅ |
| Runtime Executed | ✅ |
| Runtime Verified | ❌ |
| Regression Tested | ✅ |
| Evidence Collected | ✅ |
| No Critical Bugs | ❌ |
| No Verifier Assumptions | ✅ |
| No Placeholder Logic | ✅ |
| No Unsupported PASS | ❌ |

## 🟢 01_Environment
### Metrics
- **db_connected**: True
- **models_loaded**: True

## 🟢 02_Ingestion
### Metrics
- **ingested**: 15
- **failed**: 0
- **total_bytes**: 378388

## 🟢 03_Processing
### Metrics
- **docs_checked**: 15

## 🟢 04_Chunking
### Metrics
- **total_chunks**: 224
- **average_chunk_size**: 1725

## 🟢 05_Embeddings
### Metrics
- **total_embeddings**: 224
- **orphan_embeddings**: 0
- **missing_embeddings**: 0

## 🔴 06_Database
**Classification:** Application Bug

### Evidence
- Saved EXPLAIN ANALYZE for vector search.
- *Artifact:* `verification/artifacts/sql/vector_search.txt`
### Errors
- Failed to generate query plans or check integrity: ProgrammingError('(sqlalchemy.dialects.postgresql.asyncpg.ProgrammingError) <class \'asyncpg.exceptions.UndefinedTableError\'>: relation "knowledge_documents" does not exist')

## 🔴 07_Planner
**Classification:** Application Bug

### Metrics
- **passed_queries**: 0
- **failed_queries**: 8
- **determinism_runs**: 0
### Errors
- Exception on query 'What is this document about?': JSONDecodeError('Extra data: line 2 column 1 (char 34)')
- Exception on query 'Summarize the key points.': JSONDecodeError('Extra data: line 2 column 1 (char 35)')
- Exception on query 'Find information about Python.': JSONDecodeError('Extra data: line 2 column 1 (char 34)')
- Exception on query 'Compare strategy A and strategy B.': JSONDecodeError('Extra data: line 2 column 1 (char 34)')
- Exception on query 'What is the timeline of events?': JSONDecodeError('Extra data: line 2 column 1 (char 34)')
- Exception on query 'Give me a specific fact.': JSONDecodeError('Extra data: line 2 column 1 (char 34)')
- Exception on query 'Provide an overview of the document.': JSONDecodeError('Extra data: line 2 column 1 (char 35)')
- Exception on query 'Look up this section.': JSONDecodeError('Extra data: line 2 column 1 (char 34)')

## 🔴 08_Retrieval
**Classification:** Regression

### Metrics
- **total_retrieved_chunks**: 40
### Evidence
- q1 top scores: [0.03645516559481621, 0.008827277459204197, 0.0001218740435433574]
- q1 returned chunks: 5
### Errors
- Query 'Find information about Python.': Top chunk did not contain any expected keywords: ['limit', 'window']
- Query 'Compare strategy A and strategy B.': Top chunk did not contain any expected keywords: ['timestamp', 'windowms']
- Query 'What is the timeline of events?': Top chunk did not contain any expected keywords: ['require', 'limiter']
- Query 'Give me a specific fact.': Top chunk did not contain any expected keywords: ['number', 'address']
- Query 'Provide an overview of the document.': Top chunk did not contain any expected keywords: ['within', 'parameter']
- Query 'Look up this section.': Top chunk did not contain any expected keywords: ['maximum', 'allowed']

## 🟢 09_Prompt

## 🟢 10_LLM

## 🟢 11_Streaming
### Metrics
- **ttft_ms**: 50362.32924461365
- **tokens_sec**: 338.65452314052254
- **total_tokens**: 10

## 🟢 12_Conversation
### Metrics
- **turns_completed**: 5
- **db_message_count**: 12
### Evidence
- Session ID created: 18fcf7bb-046e-49d8-8370-f1bfb1f98551
- Database cross-verification: session exists.
- Database cross-verification: 12 messages persisted.

## 🔴 13_Performance
### Metrics
- **01_Environment_health_check_avg_ms**: 442.0790672302246
- **01_Environment_db_check_avg_ms**: 58.60710144042969
- **global_execute_01_Environment_avg_ms**: 500.7739067077637
- **02_Ingestion_golden_ingestion_avg_ms**: 69489.93992805481
- **global_execute_02_Ingestion_avg_ms**: 69490.0095462799
- **03_Processing_metadata_validation_avg_ms**: 370.8057403564453
- **global_execute_03_Processing_avg_ms**: 370.837926864624
- **04_Chunking_chunk_distribution_avg_ms**: 406.64124488830566
- **global_execute_04_Chunking_avg_ms**: 406.6810607910156
- **05_Embeddings_vector_integrity_avg_ms**: 30.601024627685547
- **global_execute_05_Embeddings_avg_ms**: 30.68089485168457
- **06_Database_explain_analyze_avg_ms**: 15.513896942138672
- **global_execute_06_Database_avg_ms**: 15.812873840332031
- **07_Planner_planner_validation_avg_ms**: 353923.76136779785
- **global_execute_07_Planner_avg_ms**: 353924.24058914185
- **08_Retrieval_retrieval_validation_avg_ms**: 13413.557767868042
- **global_execute_08_Retrieval_avg_ms**: 13415.473937988281
- **09_Prompt_prompt_validation_avg_ms**: 13602.048873901367
- **global_execute_09_Prompt_avg_ms**: 13604.140758514404
- **10_LLM_llm_generation_avg_ms**: 19359.158992767334
- **global_execute_10_LLM_avg_ms**: 19359.193086624146
- **11_Streaming_streaming_metrics_avg_ms**: 50391.8662071228
- **global_execute_11_Streaming_avg_ms**: 50391.900062561035
- **12_Conversation_multi_turn_chat_avg_ms**: 298913.0365848541
- **global_execute_12_Conversation_avg_ms**: 298913.0914211273
### Errors
- Performance for 07_Planner_planner_validation exceeded threshold: 353923.76ms > 120000ms
- Performance for global_execute_07_Planner exceeded threshold: 353924.24ms > 120000ms
- Performance for 12_Conversation_multi_turn_chat exceeded threshold: 298913.04ms > 120000ms
- Performance for global_execute_12_Conversation exceeded threshold: 298913.09ms > 120000ms

## 🟢 14_Stress
### Metrics
- **tier_2_success_pct**: 100.0
- **tier_2_latency**: 53.6051127910614
- **tier_3_success_pct**: 100.0
- **tier_3_latency**: 94.3220067024231
- **tier_5_success_pct**: 100.0
- **tier_5_latency**: 123.34790921211243

## 🟢 15_UI
### Evidence
- GET /docs returned 200 OK (1016 bytes).
- GET /openapi.json returned 200 OK (6484 bytes).
- openapi.json parsed successfully, valid schema detected.
- GET /api/v1/knowledge/health returned 200 OK (371 bytes).

## 🟢 16_Code_Audit
### Metrics
- **files_scanned**: 88
- **violations_found**: 0
### Evidence
- Scanned 88 Python files.
- No unauthorized placeholder logic found.

