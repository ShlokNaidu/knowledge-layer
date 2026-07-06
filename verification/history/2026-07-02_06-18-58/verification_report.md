# Document Intelligence Service - Verification Report

**Overall Score:** 37.5%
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

## 🔴 03_Processing
### Metrics
- **docs_checked**: 15
### Errors
- Document 52fbf5a6-6d42-4906-9ca8-d438370b3546 has no metadata.
- Document 18152d45-1f3e-4728-9318-1e162476fecc has no metadata.
- Document f5523efe-7f87-4441-84d0-9122bce70f56 has no metadata.
- Document fcdb0e47-db2f-4ca5-95a4-225b27a178aa has no metadata.
- Document 825decd8-7dee-451d-b087-6c974c920d9f has no metadata.
- Document e99332bb-6219-4e7a-828a-3911d20ad9f2 has no metadata.
- Document e5d4e3b7-85b3-4c7a-bf58-ddc51f10a841 has no metadata.
- Document 5a3668a6-2538-43f3-89e9-cad034d1f224 has no metadata.
- Document 673ea88a-bbd4-4ffc-be2d-fa09e33d3943 has no metadata.
- Document 22b2f15b-cbde-4fcb-8dc0-d84a3ca1c72c has no metadata.
- Document 70ce8141-b724-480e-8542-6ebfec0378bd has no metadata.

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
- Exception on query 'What is this document about?': 
- Exception on query 'Summarize the key points.': 
- Exception on query 'Find information about Python.': 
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
- Chat API failed: 422

## 🔴 11_Streaming
### Metrics
- **ttft_ms**: 0
- **tokens_sec**: 0.0
- **total_tokens**: 0
### Errors
- Streaming API failed: 422
- No tokens were streamed.

## 🔴 12_Conversation
### Errors
- Failed to start convo: 422

## 🔴 13_Performance
### Metrics
- **01_Environment_health_check_avg_ms**: 446.8402862548828
- **01_Environment_db_check_avg_ms**: 56.97751045227051
- **global_execute_01_Environment_avg_ms**: 503.9529800415039
- **02_Ingestion_golden_ingestion_avg_ms**: 60686.394453048706
- **global_execute_02_Ingestion_avg_ms**: 60686.45405769348
- **03_Processing_metadata_validation_avg_ms**: 363.7347221374512
- **global_execute_03_Processing_avg_ms**: 363.7659549713135
- **04_Chunking_chunk_distribution_avg_ms**: 359.44080352783203
- **global_execute_04_Chunking_avg_ms**: 359.47728157043457
- **05_Embeddings_vector_integrity_avg_ms**: 23.429393768310547
- **global_execute_05_Embeddings_avg_ms**: 23.500919342041016
- **06_Database_explain_analyze_avg_ms**: 8.700132369995117
- **global_execute_06_Database_avg_ms**: 9.01341438293457
- **07_Planner_planner_validation_avg_ms**: 33836.69900894165
- **global_execute_07_Planner_avg_ms**: 33840.6035900116
- **08_Retrieval_retrieval_validation_avg_ms**: 27926.156997680664
- **global_execute_08_Retrieval_avg_ms**: 27930.37724494934
- **09_Prompt_prompt_validation_avg_ms**: 27010.481119155884
- **global_execute_09_Prompt_avg_ms**: 27014.625787734985
- **10_LLM_llm_generation_avg_ms**: 343.0800437927246
- **global_execute_10_LLM_avg_ms**: 343.1119918823242
- **11_Streaming_streaming_metrics_avg_ms**: 337.27574348449707
- **global_execute_11_Streaming_avg_ms**: 337.30316162109375
- **12_Conversation_multi_turn_chat_avg_ms**: 341.1521911621094
- **global_execute_12_Conversation_avg_ms**: 341.17794036865234
### Errors
- Performance for 02_Ingestion_golden_ingestion exceeded threshold: 60686.39ms > 15000ms
- Performance for global_execute_02_Ingestion exceeded threshold: 60686.45ms > 15000ms
- Performance for 07_Planner_planner_validation exceeded threshold: 33836.70ms > 15000ms
- Performance for global_execute_07_Planner exceeded threshold: 33840.60ms > 15000ms
- Performance for 08_Retrieval_retrieval_validation exceeded threshold: 27926.16ms > 15000ms
- Performance for global_execute_08_Retrieval exceeded threshold: 27930.38ms > 15000ms
- Performance for 09_Prompt_prompt_validation exceeded threshold: 27010.48ms > 15000ms
- Performance for global_execute_09_Prompt exceeded threshold: 27014.63ms > 15000ms

## 🔴 14_Stress
### Metrics
- **tier_5_success_pct**: 0.0
- **tier_5_latency**: 0.01188969612121582
- **tier_10_success_pct**: 0.0
- **tier_10_latency**: 0.018372058868408203
- **tier_25_success_pct**: 0.0
- **tier_25_latency**: 0.051525115966796875
- **tier_50_success_pct**: 0.0
- **tier_50_latency**: 0.09710359573364258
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

