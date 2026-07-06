# Document Intelligence Service - Verification Report

**Overall Score:** 43.8%
**Verdict:** ❌ NOT PRODUCTION READY

## 🔴 01_Environment
### Errors
- Failed to reach API: All connection attempts failed

## 🔴 02_Ingestion
### Metrics
- **ingested**: 9
- **failed**: 6
- **total_bytes**: 278373
### Errors
- Exception on response_1.json: All connection attempts failed
- Exception on response_2.json: All connection attempts failed
- Exception on response_1.json: All connection attempts failed
- Exception on response_2.json: All connection attempts failed
- Exception on output_1.json: All connection attempts failed
- Exception on output_2.json: All connection attempts failed

## 🟢 03_Processing
### Metrics
- **docs_checked**: 9

## 🟢 04_Chunking
### Metrics
- **total_chunks**: 148
- **average_chunk_size**: 1872

## 🟢 05_Embeddings
### Metrics
- **total_embeddings**: 148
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
- Exception on query 'Compare strategy A and strategy B.': 
- Exception on query 'What is the timeline of events?': 
- Exception on query 'Give me a specific fact.': 
- Exception on query 'Provide an overview of the document.': 
- Exception on query 'Look up this section.': 

## 🔴 08_Retrieval
### Metrics
- **total_retrieved_chunks**: 0
### Errors
- Exception on query 'What is this document about?': 
- Exception on query 'Summarize the key points.': 
- Exception on query 'Find information about Python.': 

## 🟢 09_Prompt

## 🔴 10_LLM
### Errors
- LLM did not respond correctly. Got: [llm error: no groq_api_key configured in environment.]

## 🟢 11_Streaming
### Metrics
- **ttft_ms**: 3215.975046157837
- **tokens_sec**: 56.828767308890875
- **total_tokens**: 1

## 🟢 12_Conversation
### Metrics
- **turns_completed**: 5

## 🔴 13_Performance
### Metrics
- **01_Environment_health_check_avg_ms**: 2492.393732070923
- **01_Environment_db_check_avg_ms**: 58.6543083190918
- **global_execute_01_Environment_avg_ms**: 2551.784038543701
- **02_Ingestion_golden_ingestion_avg_ms**: 55719.72751617432
- **global_execute_02_Ingestion_avg_ms**: 55719.78759765625
- **03_Processing_metadata_validation_avg_ms**: 375.9286403656006
- **global_execute_03_Processing_avg_ms**: 375.95677375793457
- **04_Chunking_chunk_distribution_avg_ms**: 368.72267723083496
- **global_execute_04_Chunking_avg_ms**: 368.7465190887451
- **05_Embeddings_vector_integrity_avg_ms**: 27.6031494140625
- **global_execute_05_Embeddings_avg_ms**: 27.654170989990234
- **06_Database_explain_analyze_avg_ms**: 9.778499603271484
- **global_execute_06_Database_avg_ms**: 10.089397430419922
- **07_Planner_planner_validation_avg_ms**: 42645.254611968994
- **global_execute_07_Planner_avg_ms**: 42645.76005935669
- **08_Retrieval_retrieval_validation_avg_ms**: 25924.748182296753
- **global_execute_08_Retrieval_avg_ms**: 25926.60355567932
- **09_Prompt_prompt_validation_avg_ms**: 14496.770858764648
- **global_execute_09_Prompt_avg_ms**: 14498.88277053833
- **10_LLM_llm_generation_avg_ms**: 3263.0722522735596
- **global_execute_10_LLM_avg_ms**: 3263.10396194458
- **11_Streaming_streaming_metrics_avg_ms**: 3233.5801124572754
- **global_execute_11_Streaming_avg_ms**: 3233.6111068725586
- **12_Conversation_multi_turn_chat_avg_ms**: 18201.618671417236
- **global_execute_12_Conversation_avg_ms**: 18201.64918899536
### Errors
- Performance for 02_Ingestion_golden_ingestion exceeded threshold: 55719.73ms > 15000ms
- Performance for global_execute_02_Ingestion exceeded threshold: 55719.79ms > 15000ms
- Performance for 07_Planner_planner_validation exceeded threshold: 42645.25ms > 15000ms
- Performance for global_execute_07_Planner exceeded threshold: 42645.76ms > 15000ms
- Performance for 08_Retrieval_retrieval_validation exceeded threshold: 25924.75ms > 15000ms
- Performance for global_execute_08_Retrieval exceeded threshold: 25926.60ms > 15000ms
- Performance for 12_Conversation_multi_turn_chat exceeded threshold: 18201.62ms > 15000ms
- Performance for global_execute_12_Conversation exceeded threshold: 18201.65ms > 15000ms

## 🔴 14_Stress
### Metrics
- **tier_5_success_pct**: 100.0
- **tier_5_latency**: 14.348764181137085
- **tier_10_success_pct**: 100.0
- **tier_10_latency**: 27.936519145965576
- **tier_25_success_pct**: 44.0
- **tier_25_latency**: 61.84208035469055
- **tier_50_success_pct**: 24.0
- **tier_50_latency**: 66.48444890975952
### Errors
- Tier 25 had 14 failures.
- Tier 50 had 38 failures.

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

