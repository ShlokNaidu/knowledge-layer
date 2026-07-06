# Document Intelligence Service - Verification Report

**Overall Score:** 25.0%
**Verdict:** ❌ NOT PRODUCTION READY

## 🔴 01_Environment
### Metrics
- **db_connected**: None
- **models_loaded**: None
### Errors
- Database is not connected.
- Models (Embedding/Reranker) are not loaded.

## 🟢 02_Ingestion
### Metrics
- **ingested**: 15
- **failed**: 0
- **total_bytes**: 378388

## 🔴 03_Processing
### Errors
- Failed to fetch documents: 404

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
- API Error on query 'What is this document about?': 404
- API Error on query 'Summarize the key points.': 404
- API Error on query 'Find information about Python.': 404
- API Error on query 'Compare strategy A and strategy B.': 404
- API Error on query 'What is the timeline of events?': 404
- API Error on query 'Give me a specific fact.': 404
- API Error on query 'Provide an overview of the document.': 404
- API Error on query 'Look up this section.': 404

## 🔴 08_Retrieval
### Metrics
- **total_retrieved_chunks**: 0
### Errors
- API Error on query 'What is this document about?': 404
- API Error on query 'Summarize the key points.': 404
- API Error on query 'Find information about Python.': 404
- API Error on query 'Compare strategy A and strategy B.': 404
- API Error on query 'What is the timeline of events?': 404
- API Error on query 'Give me a specific fact.': 404
- API Error on query 'Provide an overview of the document.': 404
- API Error on query 'Look up this section.': 404

## 🔴 09_Prompt
### Errors
- API Error on query 'What is this document about?': 404
- API Error on query 'Summarize the key points.': 404
- API Error on query 'Find information about Python.': 404
- API Error on query 'Compare strategy A and strategy B.': 404
- API Error on query 'What is the timeline of events?': 404
- API Error on query 'Give me a specific fact.': 404
- API Error on query 'Provide an overview of the document.': 404
- API Error on query 'Look up this section.': 404

## 🔴 10_LLM
### Errors
- Chat API failed: 404

## 🔴 11_Streaming
### Metrics
- **ttft_ms**: 0
- **tokens_sec**: 0.0
- **total_tokens**: 0
### Errors
- Streaming API failed: 404
- No tokens were streamed.

## 🔴 12_Conversation
### Errors
- Failed to start convo: 404

## 🔴 13_Performance
### Metrics
- **01_Environment_health_check_avg_ms**: 451.31587982177734
- **01_Environment_db_check_avg_ms**: 60.76669692993164
- **global_execute_01_Environment_avg_ms**: 512.1564865112305
- **02_Ingestion_golden_ingestion_avg_ms**: 62839.86759185791
- **global_execute_02_Ingestion_avg_ms**: 62839.92671966553
- **03_Processing_metadata_validation_avg_ms**: 369.22407150268555
- **global_execute_03_Processing_avg_ms**: 369.2517280578613
- **04_Chunking_chunk_distribution_avg_ms**: 378.0674934387207
- **global_execute_04_Chunking_avg_ms**: 378.0949115753174
- **05_Embeddings_vector_integrity_avg_ms**: 28.567075729370117
- **global_execute_05_Embeddings_avg_ms**: 28.643369674682617
- **06_Database_explain_analyze_avg_ms**: 10.350227355957031
- **global_execute_06_Database_avg_ms**: 10.689020156860352
- **07_Planner_planner_validation_avg_ms**: 366.83058738708496
- **global_execute_07_Planner_avg_ms**: 367.3231601715088
- **08_Retrieval_retrieval_validation_avg_ms**: 368.7739372253418
- **global_execute_08_Retrieval_avg_ms**: 369.09961700439453
- **09_Prompt_prompt_validation_avg_ms**: 368.0272102355957
- **global_execute_09_Prompt_avg_ms**: 368.5576915740967
- **10_LLM_llm_generation_avg_ms**: 386.27099990844727
- **global_execute_10_LLM_avg_ms**: 386.29627227783203
- **11_Streaming_streaming_metrics_avg_ms**: 358.3717346191406
- **global_execute_11_Streaming_avg_ms**: 358.3993911743164
- **12_Conversation_multi_turn_chat_avg_ms**: 356.6272258758545
- **global_execute_12_Conversation_avg_ms**: 356.6856384277344
### Errors
- Performance for 02_Ingestion_golden_ingestion exceeded threshold: 62839.87ms > 15000ms
- Performance for global_execute_02_Ingestion exceeded threshold: 62839.93ms > 15000ms

## 🔴 14_Stress
### Metrics
- **tier_5_success_pct**: 0.0
- **tier_5_latency**: 0.009557723999023438
- **tier_10_success_pct**: 0.0
- **tier_10_latency**: 0.014620304107666016
- **tier_25_success_pct**: 0.0
- **tier_25_latency**: 0.048056602478027344
- **tier_50_success_pct**: 0.0
- **tier_50_latency**: 0.0928654670715332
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
- **scaffolds_found**: 16
### Errors
- Scaffold found in knowledge.py:103 -> # Just returning a placeholder graph structure for now, but not static.
- Scaffold found in base.py:21 -> pass
- Scaffold found in base.py:31 -> pass
- Scaffold found in main.py:41 -> # Dummy stats for MVP
- Scaffold found in base.py:17 -> pass
- Scaffold found in expander.py:34 -> # We mock the repository call structure as requested by architecture
- Scaffold found in reranker.py:12 -> pass
- Scaffold found in exceptions.py:3 -> pass
- Scaffold found in exceptions.py:6 -> pass
- Scaffold found in exceptions.py:9 -> pass
- Scaffold found in exceptions.py:12 -> pass
- Scaffold found in exceptions.py:15 -> pass
- Scaffold found in exceptions.py:18 -> pass
- Scaffold found in retrieval.py:12 -> pass
- Scaffold found in base_provider.py:18 -> pass
- Scaffold found in base_provider.py:30 -> pass

