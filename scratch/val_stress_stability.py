import asyncio
import httpx
import time
import json
import subprocess
import os
import psutil
from pathlib import Path

API_URL = "http://127.0.0.1:8000"

async def run_concurrent_batch(client, concurrency_level, query_payload):
    tasks = []
    
    # We want to measure the throughput of the burst
    t0 = time.perf_counter()
    for _ in range(concurrency_level):
        tasks.append(client.post(f"{API_URL}/api/v1/knowledge/retrieve", json=query_payload))
        
    results = await asyncio.gather(*tasks, return_exceptions=True)
    t1 = time.perf_counter()
    
    success_count = sum(1 for r in results if not isinstance(r, Exception) and r.status_code == 200)
    error_count = concurrency_level - success_count
    
    elapsed = t1 - t0
    throughput = success_count / elapsed if elapsed > 0 else 0
    
    return {
        "concurrency": concurrency_level,
        "elapsed_s": round(elapsed, 3),
        "success": success_count,
        "errors": error_count,
        "throughput_req_per_s": round(throughput, 2)
    }

async def run_stress_test():
    levels = [10, 25, 50, 100]
    payload = {"query": "AI automation trends", "limit": 3, "strategy": "DENSE"} # Use DENSE to avoid blowing up reranker instantly
    
    # Use larger connection pool for 100 concurrent
    limits = httpx.Limits(max_connections=200, max_keepalive_connections=50)
    async with httpx.AsyncClient(limits=limits, timeout=60.0) as client:
        stress_results = []
        for level in levels:
            print(f"Running Stress Test: {level} concurrent requests...")
            res = await run_concurrent_batch(client, level, payload)
            stress_results.append(res)
            await asyncio.sleep(2) # Cooldown
            
    return stress_results

async def get_api_memory(api_pid):
    try:
        proc = psutil.Process(api_pid)
        return proc.memory_info().rss / (1024**2)
    except:
        return -1

async def run_stability_test(api_pid):
    payload = {"query": "long running stability test", "limit": 3, "strategy": "HYBRID"}
    API_URL_STAB = "http://127.0.0.1:8001"
    
    stability_records = []
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        for i in range(1, 501):
            t0 = time.perf_counter()
            res = await client.post(f"{API_URL_STAB}/api/v1/knowledge/retrieve", json=payload)
            t1 = time.perf_counter()
            
            if i % 50 == 0 or i == 1:
                stats_res = await client.get(f"{API_URL_STAB}/api/v1/knowledge/stats")
                stats = stats_res.json() if stats_res.status_code == 200 else {}
                
                mem_mb = await get_api_memory(api_pid)
                
                stability_records.append({
                    "request_num": i,
                    "latency_s": round(t1 - t0, 3),
                    "memory_mb": round(mem_mb, 2),
                    "bm25_corpus_size": stats.get("bm25_corpus_size", -1),
                    "model_instance_id": stats.get("embedding_model", "unknown")
                })
                print(f"Stability Iteration {i}/500: Latency={t1-t0:.3f}s, Mem={mem_mb:.1f}MB")
                
    return stability_records

async def main():
    print("Starting API for Stress Testing...")
    env = os.environ.copy()
    env["PYTHONPATH"] = "."
    
    def start_api(log_name, port="8000"):
        return subprocess.Popen(
            ["uv", "run", "uvicorn", "knowledge_service.api.main:app", "--port", port, "--workers", "1"],
            env=env,
            stdout=open(log_name, "w"),
            stderr=subprocess.STDOUT
        )
        
    api_proc = start_api("scratch/api_stress.log", "8000")
    time.sleep(45) # Cold start
    
    try:
        print("Starting Stress Test...")
        stress_res = await run_stress_test()
    finally:
        api_proc.terminate()
        api_proc.wait()
        
    print("Restarting API for Stability Test on port 8001...")
    api_proc = start_api("scratch/api_stability.log", "8001")
    time.sleep(45) # Cold start
    
    try:
        print("Starting Long Running Stability Test (500 requests)...")
        stability_res = await run_stability_test(api_proc.pid)
        
        results = {
            "stress_test": stress_res,
            "stability_test": stability_res
        }
        
        Path("scratch/val_stress_results.json").write_text(json.dumps(results, indent=2))
        print("Done. Results in scratch/val_stress_results.json")
        
    finally:
        api_proc.terminate()
        api_proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
