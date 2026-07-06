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
- **docs_checked**: 30

## 🟢 04_Chunking
### Metrics
- **total_chunks**: 448
- **average_chunk_size**: 1725

## 🟢 05_Embeddings
### Metrics
- **total_embeddings**: 448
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

## 🟢 09_Prompt

## 🟢 10_LLM

## 🔴 11_Streaming
### Metrics
- **ttft_ms**: 0
- **tokens_sec**: 0.0
- **total_tokens**: 0
### Errors
- Exception during streaming test: 

## 🔴 12_Conversation
### Errors
- Exception during conversation test: 

## 🟢 13_Performance
### Metrics
- **01_Environment_health_check_avg_ms**: 450.1059055328369
- **01_Environment_db_check_avg_ms**: 59.7071647644043
- **global_execute_01_Environment_avg_ms**: 510.22934913635254
- **02_Ingestion_golden_ingestion_avg_ms**: 65982.75184631348
- **global_execute_02_Ingestion_avg_ms**: 65982.80930519104
- **03_Processing_metadata_validation_avg_ms**: 383.41236114501953
- **global_execute_03_Processing_avg_ms**: 383.4424018859863
- **04_Chunking_chunk_distribution_avg_ms**: 361.9265556335449
- **global_execute_04_Chunking_avg_ms**: 361.9530200958252
- **05_Embeddings_vector_integrity_avg_ms**: 26.517152786254883
- **global_execute_05_Embeddings_avg_ms**: 26.636600494384766
- **06_Database_explain_analyze_avg_ms**: 10.632514953613281
- **global_execute_06_Database_avg_ms**: 10.987043380737305
- **07_Planner_planner_validation_avg_ms**: 43257.86828994751
- **global_execute_07_Planner_avg_ms**: 43258.44669342041
- **08_Retrieval_retrieval_validation_avg_ms**: 22512.97879219055
- **global_execute_08_Retrieval_avg_ms**: 22515.00129699707
- **09_Prompt_prompt_validation_avg_ms**: 15596.550226211548
- **global_execute_09_Prompt_avg_ms**: 15598.742485046387
- **10_LLM_llm_generation_avg_ms**: 7568.592548370361
- **global_execute_10_LLM_avg_ms**: 7568.675518035889
- **11_Streaming_streaming_metrics_avg_ms**: 30402.034282684326
- **global_execute_11_Streaming_avg_ms**: 30402.077198028564
- **12_Conversation_multi_turn_chat_avg_ms**: 39461.251974105835
- **global_execute_12_Conversation_avg_ms**: 39461.33303642273

## 🔴 14_Stress
### Metrics
- **tier_5_success_pct**: 20.0
- **tier_5_latency**: 60.02436637878418
- **tier_10_success_pct**: 30.0
- **tier_10_latency**: 60.04780459403992
- **tier_25_success_pct**: 0.0
- **tier_25_latency**: 60.11044192314148
- **tier_50_success_pct**: 0.0
- **tier_50_latency**: 83.76707935333252
### Errors
- Tier 5 had 4 failures.
- Tier 10 had 7 failures.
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

