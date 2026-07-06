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

## 🔴 01_Environment
**Classification:** Infrastructure Error

### Errors
- Failed to reach API: ConnectError('All connection attempts failed')

## 🔴 02_Ingestion
### Metrics
- **ingested**: 0
- **failed**: 15
- **total_bytes**: 0
### Errors
- Exception on response_1.json: ConnectError('All connection attempts failed')
- Exception on response_2.json: ConnectError('All connection attempts failed')
- Exception on response_1.json: ConnectError('All connection attempts failed')
- Exception on response_2.json: ConnectError('All connection attempts failed')
- Exception on output_1.json: ConnectError('All connection attempts failed')
- Exception on output_2.json: ConnectError('All connection attempts failed')
- Exception on output_3.json: ConnectError('All connection attempts failed')
- Exception on doc_0fe25720e2c3.json: ConnectError('All connection attempts failed')
- Exception on doc_1d024c512d1a.json: ConnectError('All connection attempts failed')
- Exception on doc_1e1dd69abfce.json: ConnectError('All connection attempts failed')
- Exception on Report_create_me_detailed_research_on_20260625_112353.json: ConnectError('All connection attempts failed')
- Exception on Report_how_will_ai_affect_employment_20260624_164648.json: ConnectError('All connection attempts failed')
- Exception on Report_What_is_the_impact_of_using_ai_20260629_164446.json: ConnectError('All connection attempts failed')
- Exception on a76e738f-30b8-4d28-9e86-c27512c889d7_report.json: ConnectError('All connection attempts failed')
- Exception on a83ba76e-d20e-403a-97f7-b563fc3e602b_report.json: ConnectError('All connection attempts failed')
- No documents were ingested!

## 🔴 03_Processing
**Classification:** Verification Failure

### Errors
- Unhandled exception: All connection attempts failed

## 🔴 04_Chunking
**Classification:** Verification Failure

### Errors
- Unhandled exception: All connection attempts failed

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
**Classification:** Infrastructure Error

### Metrics
- **passed_queries**: 0
- **failed_queries**: 8
- **determinism_runs**: 0
### Errors
- Exception on query 'What is this document about?': ConnectError('All connection attempts failed')
- Exception on query 'Summarize the key points.': ConnectError('All connection attempts failed')
- Exception on query 'Find information about Python.': ConnectError('All connection attempts failed')
- Exception on query 'Compare strategy A and strategy B.': ConnectError('All connection attempts failed')
- Exception on query 'What is the timeline of events?': ConnectError('All connection attempts failed')
- Exception on query 'Give me a specific fact.': ConnectError('All connection attempts failed')
- Exception on query 'Provide an overview of the document.': ConnectError('All connection attempts failed')
- Exception on query 'Look up this section.': ConnectError('All connection attempts failed')

## 🔴 08_Retrieval
**Classification:** Infrastructure Error

### Metrics
- **total_retrieved_chunks**: 0
### Errors
- Exception on query 'What is this document about?': ConnectError('All connection attempts failed')
- Exception on query 'Summarize the key points.': ConnectError('All connection attempts failed')
- Exception on query 'Find information about Python.': ConnectError('All connection attempts failed')
- Exception on query 'Compare strategy A and strategy B.': ConnectError('All connection attempts failed')
- Exception on query 'What is the timeline of events?': ConnectError('All connection attempts failed')
- Exception on query 'Give me a specific fact.': ConnectError('All connection attempts failed')
- Exception on query 'Provide an overview of the document.': ConnectError('All connection attempts failed')
- Exception on query 'Look up this section.': ConnectError('All connection attempts failed')

## 🔴 09_Prompt
**Classification:** Infrastructure Error

### Errors
- Exception on query 'What is this document about?': ConnectError('All connection attempts failed')
- Exception on query 'Summarize the key points.': ConnectError('All connection attempts failed')
- Exception on query 'Find information about Python.': ConnectError('All connection attempts failed')
- Exception on query 'Compare strategy A and strategy B.': ConnectError('All connection attempts failed')
- Exception on query 'What is the timeline of events?': ConnectError('All connection attempts failed')
- Exception on query 'Give me a specific fact.': ConnectError('All connection attempts failed')
- Exception on query 'Provide an overview of the document.': ConnectError('All connection attempts failed')
- Exception on query 'Look up this section.': ConnectError('All connection attempts failed')

## 🔴 10_LLM
**Classification:** Infrastructure Error

### Errors
- Exception during LLM test: ConnectError('All connection attempts failed')

## 🔴 11_Streaming
**Classification:** Infrastructure Error

### Metrics
- **ttft_ms**: 0
- **tokens_sec**: 0.0
- **total_tokens**: 0
### Errors
- Exception during streaming test: ConnectError('All connection attempts failed')

## 🔴 12_Conversation
**Classification:** Infrastructure Error

### Errors
- Exception during conversation test: ConnectError('All connection attempts failed')

## 🟢 13_Performance
### Metrics
- **01_Environment_health_check_avg_ms**: 2477.3404598236084
- **01_Environment_db_check_avg_ms**: 82.35454559326172
- **global_execute_01_Environment_avg_ms**: 2560.532808303833
- **02_Ingestion_golden_ingestion_avg_ms**: 31034.379959106445
- **global_execute_02_Ingestion_avg_ms**: 31035.561561584473
- **03_Processing_metadata_validation_avg_ms**: 2401.2694358825684
- **global_execute_03_Processing_avg_ms**: 2485.584020614624
- **04_Chunking_chunk_distribution_avg_ms**: 2372.9114532470703
- **global_execute_04_Chunking_avg_ms**: 2377.1300315856934
- **05_Embeddings_vector_integrity_avg_ms**: 24.579286575317383
- **global_execute_05_Embeddings_avg_ms**: 24.641036987304688
- **06_Database_explain_analyze_avg_ms**: 14.02592658996582
- **global_execute_06_Database_avg_ms**: 14.308929443359375
- **07_Planner_planner_validation_avg_ms**: 16703.71103286743
- **global_execute_07_Planner_avg_ms**: 16704.817295074463
- **08_Retrieval_retrieval_validation_avg_ms**: 16660.370349884033
- **global_execute_08_Retrieval_avg_ms**: 16662.099838256836
- **09_Prompt_prompt_validation_avg_ms**: 16660.677909851074
- **global_execute_09_Prompt_avg_ms**: 16662.256240844727
- **10_LLM_llm_generation_avg_ms**: 2380.2409172058105
- **global_execute_10_LLM_avg_ms**: 2382.7857971191406
- **11_Streaming_streaming_metrics_avg_ms**: 2491.8551445007324
- **global_execute_11_Streaming_avg_ms**: 2492.626428604126
- **12_Conversation_multi_turn_chat_avg_ms**: 2387.491226196289
- **global_execute_12_Conversation_avg_ms**: 2390.061616897583

## 🟢 14_Stress
### Metrics
- **tier_2_success_pct**: 100.0
- **tier_2_latency**: 1.9933125972747803
- **tier_3_success_pct**: 100.0
- **tier_3_latency**: 1.8032569885253906
- **tier_5_success_pct**: 100.0
- **tier_5_latency**: 2.721238613128662

## 🟢 15_UI
### Evidence
- GET /docs returned 200 OK (1016 bytes).
- GET /openapi.json returned 200 OK (6484 bytes).
- openapi.json parsed successfully, valid schema detected.
- GET /api/v1/knowledge/health returned 200 OK (364 bytes).

## 🟢 16_Code_Audit
### Metrics
- **files_scanned**: 88
- **violations_found**: 0
### Evidence
- Scanned 88 Python files.
- No unauthorized placeholder logic found.

