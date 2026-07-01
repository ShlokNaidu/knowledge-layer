import asyncio
import time
import json
import httpx
import subprocess
import os
from pathlib import Path

API_URL = "http://127.0.0.1:8000"

def calculate_metrics(expected_doc_id: str, retrieved_doc_ids: list):
    hit = expected_doc_id in retrieved_doc_ids
    rank = retrieved_doc_ids.index(expected_doc_id) + 1 if hit else 0
    
    return {
        "recall_at_1": 1 if rank == 1 else 0,
        "recall_at_3": 1 if 1 <= rank <= 3 else 0,
        "recall_at_5": 1 if 1 <= rank <= 5 else 0,
        "recall_at_10": 1 if 1 <= rank <= 10 else 0,
        "mrr": 1.0 / rank if rank > 0 else 0.0,
        "hit": hit,
        "rank": rank
    }

async def execute_query(client, query_text, strategy):
    payload = {
        "query": query_text,
        "limit": 10,
        "strategy": strategy
    }
    t0 = time.perf_counter()
    res = await client.post(f"{API_URL}/api/v1/knowledge/retrieve/debug", json=payload)
    t1 = time.perf_counter()
    
    if res.status_code != 200:
        return {"error": res.text, "status": res.status_code, "latency_ms": (t1-t0)*1000}
        
    data = res.json()
    candidates = data.get("post_rerank_candidates", [])
    
    doc_ids = []
    chunk_ids = []
    for c in candidates:
        # Extract document ID from originating_document
        doc_id = c.get("originating_document", {}).get("id")
        if not doc_id:
            # Fallback: try document_id field
            doc_id = c.get("document_id")
        doc_ids.append(str(doc_id) if doc_id else None)
        chunk_ids.append(c.get("chunk_id"))
        
    return {
        "latency_ms": (t1 - t0) * 1000,
        "api_latencies": data.get("latencies", {}),
        "doc_ids": doc_ids,
        "chunk_ids": chunk_ids,
        "candidates": len(candidates)
    }

async def run_retrieval_validation():
    dataset = json.loads(Path("scratch/retrieval_dataset.json").read_text())
    
    # Use a large timeout but not infinite so it doesn't hang forever if API crashes
    client = httpx.AsyncClient(timeout=120.0)
    
    results = []
    
    for i, q in enumerate(dataset):
        q_text = q["query"]
        expected_doc_id = q.get("expected_doc_id")
        expected_file = q.get("expected_file", "unknown")
        
        if not expected_doc_id:
            print(f"[{i+1}/{len(dataset)}] SKIP '{q_text}' - no doc_id mapped")
            continue
        
        # 1. Run Hybrid (Cold on first, Warm on rest)
        res_hybrid_cold = await execute_query(client, q_text, "HYBRID")
        
        # 2. Run Dense (Warm)
        res_dense = await execute_query(client, q_text, "DENSE")
        
        # 3. Run Sparse (Warm)
        res_sparse = await execute_query(client, q_text, "SPARSE")
        
        # 4. Consistency check
        res_hybrid_warm = await execute_query(client, q_text, "HYBRID")
        
        consistent = False
        if "error" not in res_hybrid_cold and "error" not in res_hybrid_warm:
            consistent = res_hybrid_cold["chunk_ids"] == res_hybrid_warm["chunk_ids"]
            
        metrics = calculate_metrics(expected_doc_id, res_hybrid_warm.get("doc_ids", []))
        
        results.append({
            "query": q_text,
            "expected_file": expected_file,
            "expected_doc_id": expected_doc_id,
            "metrics": metrics,
            "dense_latency_ms": res_dense.get("latency_ms", 0),
            "sparse_latency_ms": res_sparse.get("latency_ms", 0),
            "hybrid_cold_latency_ms": res_hybrid_cold.get("latency_ms", 0),
            "hybrid_warm_latency_ms": res_hybrid_warm.get("latency_ms", 0),
            "consistent": consistent,
            "retrieved_doc_ids": res_hybrid_warm.get("doc_ids", [])
        })
        
        print(f"[{i+1}/{len(dataset)}] '{q_text[:50]}' -> Hit@10: {metrics['hit']} MRR: {metrics['mrr']:.2f} Rank: {metrics['rank']} [Consistent: {consistent}]")
        
    await client.aclose()
    
    # Calculate global metrics
    valid = [r for r in results if "metrics" in r]
    if not valid:
        print("No valid results!")
        return
        
    global_metrics = {
        "total_queries": len(valid),
        "mrr": sum(r["metrics"]["mrr"] for r in valid) / len(valid),
        "recall_at_1": sum(r["metrics"]["recall_at_1"] for r in valid) / len(valid),
        "recall_at_3": sum(r["metrics"]["recall_at_3"] for r in valid) / len(valid),
        "recall_at_5": sum(r["metrics"]["recall_at_5"] for r in valid) / len(valid),
        "recall_at_10": sum(r["metrics"]["recall_at_10"] for r in valid) / len(valid),
        "avg_cold_latency_ms": sum(r["hybrid_cold_latency_ms"] for r in valid) / len(valid),
        "avg_warm_latency_ms": sum(r["hybrid_warm_latency_ms"] for r in valid) / len(valid),
        "consistency_pass_rate": sum(1 for r in valid if r["consistent"]) / len(valid)
    }
    
    Path("scratch/val_retrieval_results.json").write_text(json.dumps({
        "global_metrics": global_metrics,
        "queries": results
    }, indent=2))
    
    print("\n=== GLOBAL METRICS ===")
    for k, v in global_metrics.items():
        print(f"  {k}: {v:.4f}" if isinstance(v, float) else f"  {k}: {v}")
    print("Done. Results in scratch/val_retrieval_results.json")

async def main():
    print("Starting API...")
    env = os.environ.copy()
    env["PYTHONPATH"] = "."
    api_proc = subprocess.Popen(
        ["uv", "run", "uvicorn", "knowledge_service.api.main:app", "--port", "8000"],
        env=env,
        stdout=open("scratch/api_crash.log", "w"),
        stderr=subprocess.STDOUT
    )
    
    time.sleep(45) # Cold start
    
    try:
        await run_retrieval_validation()
    finally:
        api_proc.terminate()
        api_proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
