import asyncio
import platform
import psutil
import time
import json
import os
import gc
from pathlib import Path

# Need to set ENV before imports
os.environ["POSTGRES_DB"] = "knowledge_db"

def get_env_info():
    import torch
    import sentence_transformers
    try:
        import importlib.metadata
        pg_ver = importlib.metadata.version("pgvector")
    except Exception:
        pg_ver = "unknown"
        
    return {
        "os": platform.system(),
        "os_release": platform.release(),
        "cpu": platform.processor(),
        "cores": psutil.cpu_count(logical=True),
        "total_ram_gb": round(psutil.virtual_memory().total / (1024**3), 2),
        "python_version": platform.python_version(),
        "torch_version": torch.__version__,
        "sentence_transformers_version": sentence_transformers.__version__,
        "pgvector_python_version": pg_ver
    }

def profile_models():
    # We must import internally to profile exact memory hooks for LocalModelManager
    from knowledge_service.core.models.model_manager import LocalModelManager
    import sys

    # Force cleanup before start
    gc.collect()
    process = psutil.Process()
    mem_before = process.memory_info().rss / (1024**2)

    manager = LocalModelManager()
    
    # 1. Profile Embedding Load
    t0 = time.perf_counter()
    asyncio.run(manager.get_embedding_model())
    t1 = time.perf_counter()
    
    mem_after_embed = process.memory_info().rss / (1024**2)
    
    # 2. Profile Reranker Load
    t2 = time.perf_counter()
    asyncio.run(manager.get_reranker_model())
    t3 = time.perf_counter()
    
    mem_after_rerank = process.memory_info().rss / (1024**2)
    peak_mem = mem_after_rerank  # Since this is sequential loading
    
    # Check Singleton
    manager2 = LocalModelManager()
    singleton_valid = manager is manager2

    return {
        "memory_before_load_mb": round(mem_before, 2),
        "memory_after_embedding_mb": round(mem_after_embed, 2),
        "memory_after_reranker_mb": round(mem_after_rerank, 2),
        "peak_memory_mb": round(peak_mem, 2),
        "embedding_load_time_s": round(t1 - t0, 3),
        "reranker_load_time_s": round(t3 - t2, 3),
        "singleton_verified": singleton_valid
    }

if __name__ == "__main__":
    print("Collecting Environment Information...")
    env_info = get_env_info()
    
    print("Profiling Model Lifecycle (Cold/Warm depending on HF Cache)...")
    lifecycle_info = profile_models()
    
    # We can clear and unload to simulate warm restart
    from knowledge_service.core.models.model_manager import LocalModelManager
    asyncio.run(LocalModelManager().shutdown())
    
    print("Profiling Model Lifecycle (Warm Restart)...")
    warm_lifecycle = profile_models()

    results = {
        "environment": env_info,
        "lifecycle_cold": lifecycle_info,
        "lifecycle_warm": warm_lifecycle
    }
    
    Path("scratch/val_env_results.json").write_text(json.dumps(results, indent=2))
    print("Results written to scratch/val_env_results.json")
