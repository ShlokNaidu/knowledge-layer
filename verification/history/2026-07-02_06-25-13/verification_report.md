# Document Intelligence Service - Verification Report

**Overall Score:** 43.8%
**Verdict:** ❌ NOT PRODUCTION READY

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

## 🟢 06_Database

## 🔴 07_Planner
### Metrics
- **passed_queries**: 0
- **failed_queries**: 8
### Errors
- Query 'What is this document about?' planner mismatch: Intent (Expected: GENERAL_QA, Got: None), Strategy (Expected: HYBRID, Got: None), Template (Expected: qa.md, Got: None)
- Query 'Summarize the key points.' planner mismatch: Intent (Expected: SUMMARY, Got: None), Strategy (Expected: HYBRID, Got: None), Template (Expected: summary.md, Got: None)
- Query 'Find information about Python.' planner mismatch: Intent (Expected: KEYWORD_SEARCH, Got: None), Strategy (Expected: SPARSE, Got: None), Template (Expected: keyword.md, Got: None)
- Query 'Compare strategy A and strategy B.' planner mismatch: Intent (Expected: COMPARISON, Got: None), Strategy (Expected: HYBRID, Got: None), Template (Expected: comparison.md, Got: None)
- Query 'What is the timeline of events?' planner mismatch: Intent (Expected: TIMELINE, Got: None), Strategy (Expected: HYBRID, Got: None), Template (Expected: qa.md, Got: None)
- Query 'Give me a specific fact.' planner mismatch: Intent (Expected: FACT_LOOKUP, Got: None), Strategy (Expected: DENSE, Got: None), Template (Expected: qa.md, Got: None)
- Query 'Provide an overview of the document.' planner mismatch: Intent (Expected: DOCUMENT_OVERVIEW, Got: None), Strategy (Expected: HYBRID, Got: None), Template (Expected: summary.md, Got: None)
- Query 'Look up this section.' planner mismatch: Intent (Expected: SECTION_LOOKUP, Got: None), Strategy (Expected: DENSE, Got: None), Template (Expected: qa.md, Got: None)

## 🟢 08_Retrieval
### Metrics
- **total_retrieved_chunks**: 0

## 🔴 09_Prompt
### Errors
- Query 'What is this document about?' resulted in an empty prompt.
- Query 'Summarize the key points.' resulted in an empty prompt.
- Query 'Find information about Python.' resulted in an empty prompt.
- Query 'Compare strategy A and strategy B.' resulted in an empty prompt.
- Query 'What is the timeline of events?' resulted in an empty prompt.
- Query 'Give me a specific fact.' resulted in an empty prompt.
- Query 'Provide an overview of the document.' resulted in an empty prompt.
- Query 'Look up this section.' resulted in an empty prompt.

## 🔴 10_LLM
### Errors
- Exception during LLM test: peer closed connection without sending complete message body (incomplete chunked read)

## 🔴 11_Streaming
### Metrics
- **ttft_ms**: 0
- **tokens_sec**: 0.0
- **total_tokens**: 0
### Errors
- Exception during streaming test: peer closed connection without sending complete message body (incomplete chunked read)

## 🔴 12_Conversation
### Errors
- Exception during conversation test: peer closed connection without sending complete message body (incomplete chunked read)

## 🔴 13_Performance
### Metrics
- **01_Environment_health_check_avg_ms**: 445.54686546325684
- **01_Environment_db_check_avg_ms**: 56.610107421875
- **global_execute_01_Environment_avg_ms**: 502.26545333862305
- **02_Ingestion_golden_ingestion_avg_ms**: 62937.93296813965
- **global_execute_02_Ingestion_avg_ms**: 62937.99114227295
- **03_Processing_metadata_validation_avg_ms**: 362.0436191558838
- **global_execute_03_Processing_avg_ms**: 362.0729446411133
- **04_Chunking_chunk_distribution_avg_ms**: 363.36398124694824
- **global_execute_04_Chunking_avg_ms**: 363.4028434753418
- **05_Embeddings_vector_integrity_avg_ms**: 25.187015533447266
- **global_execute_05_Embeddings_avg_ms**: 25.263071060180664
- **06_Database_explain_analyze_avg_ms**: 8.701324462890625
- **global_execute_06_Database_avg_ms**: 9.04083251953125
- **07_Planner_planner_validation_avg_ms**: 14627.663135528564
- **global_execute_07_Planner_avg_ms**: 14629.639387130737
- **08_Retrieval_retrieval_validation_avg_ms**: 14527.003288269043
- **global_execute_08_Retrieval_avg_ms**: 14528.60689163208
- **09_Prompt_prompt_validation_avg_ms**: 14282.989740371704
- **global_execute_09_Prompt_avg_ms**: 14285.011053085327
- **10_LLM_llm_generation_avg_ms**: 516.4451599121094
- **global_execute_10_LLM_avg_ms**: 516.474723815918
- **11_Streaming_streaming_metrics_avg_ms**: 355.21864891052246
- **global_execute_11_Streaming_avg_ms**: 355.2513122558594
- **12_Conversation_multi_turn_chat_avg_ms**: 356.6169738769531
- **global_execute_12_Conversation_avg_ms**: 356.6598892211914
### Errors
- Performance for 02_Ingestion_golden_ingestion exceeded threshold: 62937.93ms > 15000ms
- Performance for global_execute_02_Ingestion exceeded threshold: 62937.99ms > 15000ms

## 🔴 14_Stress
### Metrics
- **tier_5_success_pct**: 0.0
- **tier_5_latency**: 0.15292644500732422
- **tier_10_success_pct**: 0.0
- **tier_10_latency**: 0.2718019485473633
- **tier_25_success_pct**: 0.0
- **tier_25_latency**: 0.7415845394134521
- **tier_50_success_pct**: 0.0
- **tier_50_latency**: 0.7867026329040527
### Errors
- Tier 5 had 5 failures.
- Tier 10 had 10 failures.
- Tier 25 had 25 failures.
- Tier 50 had 50 failures.

## 🔴 15_UI
### Errors
- UI root returned 404

## 🔴 16_Code_Audit
### Metrics
- **scaffolds_found**: 12
### Errors
- Scaffold found in base.py:21 -> pass
- Scaffold found in base.py:31 -> pass
- Scaffold found in base.py:17 -> pass
- Scaffold found in reranker.py:12 -> pass
- Scaffold found in exceptions.py:6 -> pass
- Scaffold found in exceptions.py:9 -> pass
- Scaffold found in exceptions.py:12 -> pass
- Scaffold found in exceptions.py:15 -> pass
- Scaffold found in exceptions.py:18 -> pass
- Scaffold found in retrieval.py:12 -> pass
- Scaffold found in base_provider.py:18 -> pass
- Scaffold found in base_provider.py:30 -> pass

