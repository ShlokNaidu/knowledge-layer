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
- LLM did not respond correctly. Got: i cannot find the answer to that query in the provided documents.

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
- **01_Environment_health_check_avg_ms**: 450.93822479248047
- **01_Environment_db_check_avg_ms**: 57.64889717102051
- **global_execute_01_Environment_avg_ms**: 508.67199897766113
- **02_Ingestion_golden_ingestion_avg_ms**: 61006.98971748352
- **global_execute_02_Ingestion_avg_ms**: 61007.04860687256
- **03_Processing_metadata_validation_avg_ms**: 372.5130558013916
- **global_execute_03_Processing_avg_ms**: 372.55191802978516
- **04_Chunking_chunk_distribution_avg_ms**: 373.63600730895996
- **global_execute_04_Chunking_avg_ms**: 373.6753463745117
- **05_Embeddings_vector_integrity_avg_ms**: 24.74212646484375
- **global_execute_05_Embeddings_avg_ms**: 24.803876876831055
- **06_Database_explain_analyze_avg_ms**: 9.015083312988281
- **global_execute_06_Database_avg_ms**: 9.400606155395508
- **07_Planner_planner_validation_avg_ms**: 43173.42567443848
- **global_execute_07_Planner_avg_ms**: 43173.985719680786
- **08_Retrieval_retrieval_validation_avg_ms**: 24325.554609298706
- **global_execute_08_Retrieval_avg_ms**: 24327.394247055054
- **09_Prompt_prompt_validation_avg_ms**: 16056.009531021118
- **global_execute_09_Prompt_avg_ms**: 16058.172225952148
- **10_LLM_llm_generation_avg_ms**: 4697.266578674316
- **global_execute_10_LLM_avg_ms**: 4697.301626205444
- **11_Streaming_streaming_metrics_avg_ms**: 30355.42583465576
- **global_execute_11_Streaming_avg_ms**: 30355.48233985901
- **12_Conversation_multi_turn_chat_avg_ms**: 37488.15870285034
- **global_execute_12_Conversation_avg_ms**: 37488.31582069397

## 🔴 14_Stress
### Metrics
- **tier_5_success_pct**: 40.0
- **tier_5_latency**: 60.01505136489868
- **tier_10_success_pct**: 30.0
- **tier_10_latency**: 60.04862332344055
- **tier_25_success_pct**: 0.0
- **tier_25_latency**: 60.33328437805176
- **tier_50_success_pct**: 2.0
- **tier_50_latency**: 68.50582647323608
### Errors
- Tier 5 had 3 failures.
- Tier 10 had 7 failures.
- Tier 25 had 25 failures.
- Tier 50 had 49 failures.

## 🔴 15_UI
### Errors
- Exception fetching UI: 

## 🟢 16_Code_Audit
### Metrics
- **scaffolds_found**: 0

