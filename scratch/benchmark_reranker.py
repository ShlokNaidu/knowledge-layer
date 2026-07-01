import asyncio
import time
import tracemalloc
import sys
from knowledge_service.core.models.model_manager import LocalModelManager

async def measure_model_fetch():
    start = time.perf_counter()
    manager = LocalModelManager()
    
    # We will measure embedding and reranker fetch
    embed_start = time.perf_counter()
    embed_model = await manager.get_embedding_model()
    embed_latency = (time.perf_counter() - embed_start) * 1000
    
    rerank_start = time.perf_counter()
    reranker_model = await manager.get_reranker_model()
    reranker_latency = (time.perf_counter() - rerank_start) * 1000
    
    total_latency = (time.perf_counter() - start) * 1000
    return {
        "total_latency_ms": total_latency,
        "embed_latency_ms": embed_latency,
        "reranker_latency_ms": reranker_latency,
        "embed_id": id(embed_model),
        "reranker_id": id(reranker_model),
        "device": manager.device,
        "loaded_from_cache": total_latency < 500  # heuristic: if <500ms, it's cached
    }

async def concurrent_test():
    print("\n==========================================================")
    print("PHASE 9 — Concurrent Verification")
    print("==========================================================")
    
    # Reset the singleton to force cold concurrent initialization
    manager = LocalModelManager()
    await manager.shutdown()
    LocalModelManager._instance = None
    
    print("Executing 5 simultaneous model load requests...")
    
    start_time = time.perf_counter()
    tasks = [measure_model_fetch() for _ in range(5)]
    results = await asyncio.gather(*tasks)
    
    for i, res in enumerate(results):
        print(f"Request {i+1}:")
        print(f"  Total Latency: {res['total_latency_ms']:.2f} ms")
        print(f"  CrossEncoder Latency: {res['reranker_latency_ms']:.2f} ms")
        print(f"  Instance ID: {res['reranker_id']}")
        
    unique_ids = set([r['reranker_id'] for r in results])
    print(f"\nUnique CrossEncoder Instance IDs: {len(unique_ids)}")
    if len(unique_ids) == 1:
        print("PASS: Only ONE initialization occurred.")
    else:
        print("FAIL: Multiple instantiations occurred!")

async def sequential_test():
    print("\n==========================================================")
    print("PHASE 8 — Sequential Benchmarking (Cold vs Warm)")
    print("==========================================================")
    
    tracemalloc.start()
    current, peak = tracemalloc.get_traced_memory()
    print(f"Memory before initialization: {current / 10**6:.2f} MB")
    
    # COLD REQUEST
    print("\n--- Cold Request ---")
    res = await measure_model_fetch()
    current, _ = tracemalloc.get_traced_memory()
    print(f"Total Latency: {res['total_latency_ms']:.2f} ms")
    print(f"Reranker Latency: {res['reranker_latency_ms']:.2f} ms")
    print(f"Model Instance ID: {res['reranker_id']}")
    print(f"Device: {res['device']}")
    print(f"Loaded from cache: {res['loaded_from_cache']}")
    print(f"Memory after initialization: {current / 10**6:.2f} MB")
    
    # WARM REQUEST 2
    print("\n--- Warm Request #2 ---")
    res = await measure_model_fetch()
    print(f"Total Latency: {res['total_latency_ms']:.2f} ms")
    print(f"Reranker Latency: {res['reranker_latency_ms']:.2f} ms")
    print(f"Model Instance ID: {res['reranker_id']}")
    
    # WARM REQUEST 10
    print("\n--- Warm Request #10 ---")
    for _ in range(3, 10):
        await measure_model_fetch()
    res = await measure_model_fetch()
    current, _ = tracemalloc.get_traced_memory()
    print(f"Total Latency: {res['total_latency_ms']:.2f} ms")
    print(f"Reranker Latency: {res['reranker_latency_ms']:.2f} ms")
    print(f"Model Instance ID: {res['reranker_id']}")
    print(f"Memory after request #10: {current / 10**6:.2f} MB")
    
    # WARM REQUEST 100
    print("\n--- Warm Request #100 ---")
    for _ in range(11, 100):
        await measure_model_fetch()
    res = await measure_model_fetch()
    current, _ = tracemalloc.get_traced_memory()
    print(f"Total Latency: {res['total_latency_ms']:.2f} ms")
    print(f"Reranker Latency: {res['reranker_latency_ms']:.2f} ms")
    print(f"Model Instance ID: {res['reranker_id']}")
    print(f"Memory after request #100: {current / 10**6:.2f} MB")
    
    tracemalloc.stop()

async def run_health_check():
    print("\n==========================================================")
    print("PHASE 5 — Health Endpoint Output (Direct Call)")
    print("==========================================================")
    from knowledge_service.api.endpoints.knowledge import health_check
    res = await health_check()
    import json
    print(json.dumps(res, indent=2))

async def main():
    await concurrent_test()
    await sequential_test()
    await run_health_check()

if __name__ == "__main__":
    asyncio.run(main())
