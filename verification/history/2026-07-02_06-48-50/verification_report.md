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

## 🔴 10_LLM
### Errors
- LLM did not respond correctly. Got: [llm error: no groq_api_key configured in environment.]

## 🟢 11_Streaming
### Metrics
- **ttft_ms**: 3265.1987075805664
- **tokens_sec**: 76.85816902440813
- **total_tokens**: 1

## 🟢 12_Conversation
### Metrics
- **turns_completed**: 5

## 🔴 13_Performance
### Metrics
- **01_Environment_health_check_avg_ms**: 456.64477348327637
- **01_Environment_db_check_avg_ms**: 276.60393714904785
- **global_execute_01_Environment_avg_ms**: 733.3943843841553
- **02_Ingestion_golden_ingestion_avg_ms**: 66728.09386253357
- **global_execute_02_Ingestion_avg_ms**: 66728.15990447998
- **03_Processing_metadata_validation_avg_ms**: 374.4790554046631
- **global_execute_03_Processing_avg_ms**: 374.5138645172119
- **04_Chunking_chunk_distribution_avg_ms**: 368.4201240539551
- **global_execute_04_Chunking_avg_ms**: 368.44563484191895
- **05_Embeddings_vector_integrity_avg_ms**: 26.51524543762207
- **global_execute_05_Embeddings_avg_ms**: 26.578187942504883
- **06_Database_explain_analyze_avg_ms**: 9.45901870727539
- **global_execute_06_Database_avg_ms**: 9.767532348632812
- **07_Planner_planner_validation_avg_ms**: 42729.70104217529
- **global_execute_07_Planner_avg_ms**: 42730.35287857056
- **08_Retrieval_retrieval_validation_avg_ms**: 23158.77914428711
- **global_execute_08_Retrieval_avg_ms**: 23161.367654800415
- **09_Prompt_prompt_validation_avg_ms**: 15177.03890800476
- **global_execute_09_Prompt_avg_ms**: 15179.2151927948
- **10_LLM_llm_generation_avg_ms**: 3153.6190509796143
- **global_execute_10_LLM_avg_ms**: 3153.651475906372
- **11_Streaming_streaming_metrics_avg_ms**: 3278.2185077667236
- **global_execute_11_Streaming_avg_ms**: 3278.2487869262695
- **12_Conversation_multi_turn_chat_avg_ms**: 18884.458780288696
- **global_execute_12_Conversation_avg_ms**: 18884.49192047119
### Errors
- Performance for 02_Ingestion_golden_ingestion exceeded threshold: 66728.09ms > 15000ms
- Performance for global_execute_02_Ingestion exceeded threshold: 66728.16ms > 15000ms
- Performance for 07_Planner_planner_validation exceeded threshold: 42729.70ms > 15000ms
- Performance for global_execute_07_Planner exceeded threshold: 42730.35ms > 15000ms
- Performance for 08_Retrieval_retrieval_validation exceeded threshold: 23158.78ms > 15000ms
- Performance for global_execute_08_Retrieval exceeded threshold: 23161.37ms > 15000ms
- Performance for 09_Prompt_prompt_validation exceeded threshold: 15177.04ms > 15000ms
- Performance for global_execute_09_Prompt exceeded threshold: 15179.22ms > 15000ms
- Performance for 12_Conversation_multi_turn_chat exceeded threshold: 18884.46ms > 15000ms
- Performance for global_execute_12_Conversation exceeded threshold: 18884.49ms > 15000ms

## 🔴 14_Stress
### Metrics
- **tier_5_success_pct**: 100.0
- **tier_5_latency**: 14.48206877708435
- **tier_10_success_pct**: 100.0
- **tier_10_latency**: 29.49825119972229
- **tier_25_success_pct**: 36.0
- **tier_25_latency**: 70.84487295150757
- **tier_50_success_pct**: 8.0
- **tier_50_latency**: 75.1302330493927
### Errors
- Tier 25 had 16 failures.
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

