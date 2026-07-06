# Document Intelligence Service - Verification Report

**Overall Score:** 56.2%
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
- **passed_queries**: 2
- **failed_queries**: 6
### Errors
- Query 'Summarize the key points.' planner mismatch: Strategy (Expected: HYBRID, Got: DENSE)
- Query 'Find information about Python.' planner mismatch: Intent (Expected: KEYWORD_SEARCH, Got: GENERAL_QA), Strategy (Expected: SPARSE, Got: HYBRID), Template (Expected: keyword.md, Got: qa.md)
- Query 'Compare strategy A and strategy B.' planner mismatch: Intent (Expected: COMPARISON, Got: COMPARE)
- Query 'Give me a specific fact.' planner mismatch: Intent (Expected: FACT_LOOKUP, Got: GENERAL_QA), Strategy (Expected: DENSE, Got: HYBRID)
- Query 'Provide an overview of the document.' planner mismatch: Intent (Expected: DOCUMENT_OVERVIEW, Got: SUMMARY), Strategy (Expected: HYBRID, Got: DENSE)
- Query 'Look up this section.' planner mismatch: Intent (Expected: SECTION_LOOKUP, Got: GENERAL_QA), Strategy (Expected: DENSE, Got: HYBRID)

## 🟢 08_Retrieval
### Metrics
- **total_retrieved_chunks**: 0

## 🟢 09_Prompt

## 🔴 10_LLM
### Errors
- Exception during LLM test: name 'json' is not defined

## 🟢 11_Streaming
### Metrics
- **ttft_ms**: 3806.0104846954346
- **tokens_sec**: 4.48117540596357
- **total_tokens**: 1

## 🔴 12_Conversation
### Errors
- Exception during conversation test: name 'json' is not defined

## 🔴 13_Performance
### Metrics
- **01_Environment_health_check_avg_ms**: 447.19743728637695
- **01_Environment_db_check_avg_ms**: 58.2575798034668
- **global_execute_01_Environment_avg_ms**: 505.5272579193115
- **02_Ingestion_golden_ingestion_avg_ms**: 72994.11511421204
- **global_execute_02_Ingestion_avg_ms**: 72994.17853355408
- **03_Processing_metadata_validation_avg_ms**: 407.43088722229004
- **global_execute_03_Processing_avg_ms**: 407.46498107910156
- **04_Chunking_chunk_distribution_avg_ms**: 390.79976081848145
- **global_execute_04_Chunking_avg_ms**: 390.8357620239258
- **05_Embeddings_vector_integrity_avg_ms**: 22.48549461364746
- **global_execute_05_Embeddings_avg_ms**: 22.550582885742188
- **06_Database_explain_analyze_avg_ms**: 10.985851287841797
- **global_execute_06_Database_avg_ms**: 11.305093765258789
- **07_Planner_planner_validation_avg_ms**: 28102.29444503784
- **global_execute_07_Planner_avg_ms**: 28117.97547340393
- **08_Retrieval_retrieval_validation_avg_ms**: 18718.146324157715
- **global_execute_08_Retrieval_avg_ms**: 18720.102787017822
- **09_Prompt_prompt_validation_avg_ms**: 18629.536390304565
- **global_execute_09_Prompt_avg_ms**: 18631.628274917603
- **10_LLM_llm_generation_avg_ms**: 4469.200611114502
- **global_execute_10_LLM_avg_ms**: 4469.231367111206
- **11_Streaming_streaming_metrics_avg_ms**: 4029.174566268921
- **global_execute_11_Streaming_avg_ms**: 4029.212236404419
- **12_Conversation_multi_turn_chat_avg_ms**: 3454.4198513031006
- **global_execute_12_Conversation_avg_ms**: 3454.4451236724854
### Errors
- Performance for 02_Ingestion_golden_ingestion exceeded threshold: 72994.12ms > 15000ms
- Performance for global_execute_02_Ingestion exceeded threshold: 72994.18ms > 15000ms
- Performance for 07_Planner_planner_validation exceeded threshold: 28102.29ms > 15000ms
- Performance for global_execute_07_Planner exceeded threshold: 28117.98ms > 15000ms
- Performance for 08_Retrieval_retrieval_validation exceeded threshold: 18718.15ms > 15000ms
- Performance for global_execute_08_Retrieval exceeded threshold: 18720.10ms > 15000ms
- Performance for 09_Prompt_prompt_validation exceeded threshold: 18629.54ms > 15000ms
- Performance for global_execute_09_Prompt exceeded threshold: 18631.63ms > 15000ms

## 🔴 14_Stress
### Metrics
- **tier_5_success_pct**: 100.0
- **tier_5_latency**: 17.089772939682007
- **tier_10_success_pct**: 100.0
- **tier_10_latency**: 34.093255281448364
- **tier_25_success_pct**: 72.0
- **tier_25_latency**: 65.06702446937561
- **tier_50_success_pct**: 8.0
- **tier_50_latency**: 81.91605234146118
### Errors
- Tier 25 had 7 failures.
- Tier 50 had 46 failures.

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

