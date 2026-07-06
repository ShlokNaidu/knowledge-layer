import os
import asyncio
import httpx
import time
import json
import uuid

API_BASE = "http://127.0.0.1:8000/api/v1/knowledge"
test_doc_path = "test_verification_doc.md"

def create_test_doc():
    content = """
# Verification Target Document

This document is mixed. It has prose, code, and tables.

## 1. Overview
The document is used to test the Analysis Engine and Decision Engine.

## 2. Table Section
| ID | Description | Value |
|---|---|---|
| 1 | Test A | 100 |
| 2 | Test B | 200 |

## 3. Code Section
```python
def example_function():
    print("This is code to increase code density")
    return True
```
"""
    with open(test_doc_path, "w", encoding="utf-8") as f:
        f.write(content)

async def run_verification():
    create_test_doc()
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        print("\n--- Testing Ingestion ---")
        with open(test_doc_path, "r", encoding="utf-8") as f:
            content = f.read()
            
        payload = {
            "payload": {
                "source_agent": "DOCUMENT_ANALYSIS",
                "content": content,
                "metadata": {"title": "Verification Target V3"}
            }
        }
        
        start = time.time()
        res = await client.post(f"{API_BASE}/ingest", json=payload)
        end = time.time()
        print(f"Ingest Status: {res.status_code}")
        
        if res.status_code == 200:
            data = res.json()
            print(f"Latency: {data.get('latency')} ms")
            print(f"Chunking Pipeline Used: {data.get('chunking_pipeline')}")
            
            # Now let's test retrieval
            doc_id = data.get("id")
            print(f"\n--- Testing Retrieval (Doc ID: {doc_id}) ---")
            
            chat_payload = {
                "query": "What is the code section function?",
                "user_id": "test_verification_user",
                "metadata_filters": {}
            }
            
            chat_res = await client.post("http://127.0.0.1:8000/api/v1/chat", json=chat_payload)
            print(f"Chat Status: {chat_res.status_code}")
            
            if chat_res.status_code == 200:
                print("Chat Output Streaming...")
                full_text = ""
                async for chunk in chat_res.aiter_lines():
                    if chunk:
                        try:
                            c = json.loads(chunk)
                            if c.get("type") == "metadata":
                                print("\n\n--- Traces & Metrics ---")
                                print("Retrieval Pipeline:")
                                planner_meta = c.get("planner", {})
                                decision_trace = planner_meta.get("metadata_filters", {}).get("decision_trace", {})
                                print(decision_trace.get("retrieval_pipeline", []))
                            elif c.get("type") == "token":
                                full_text += c.get("content", "")
                        except:
                            pass
                print("\nAnswer: ", full_text)
        else:
            print(res.text)

if __name__ == "__main__":
    asyncio.run(run_verification())
