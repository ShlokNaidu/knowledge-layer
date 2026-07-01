import asyncio
import time
import os
import psutil
from knowledge_service.core.models.model_manager import LocalModelManager
from knowledge_service.services.retrieval import RetrievalService
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
from knowledge_service.infrastructure.database.session import async_session_maker
from knowledge_service.domain.models.search import SearchRequest

def get_process_rss_mb():
    process = psutil.Process(os.getpid())
    return process.memory_info().rss / (1024 * 1024)

async def verify_inference():
    print("\n==========================================================")
    print("STEP 4 & 5 — Memory Verification (RSS)")
    print("==========================================================")
    
    manager = LocalModelManager()
    await manager.shutdown()
    LocalModelManager._instance = None
    manager = LocalModelManager()
    
    rss_before = get_process_rss_mb()
    print(f"Memory before model load: {rss_before:.2f} MB")
    
    await manager.get_embedding_model()
    rss_after_embed = get_process_rss_mb()
    print(f"Memory after embedding model load: {rss_after_embed:.2f} MB")
    
    reranker_model = await manager.get_reranker_model()
    rss_after_reranker = get_process_rss_mb()
    print(f"Memory after reranker model load: {rss_after_reranker:.2f} MB")
    
    # Patch the reranker's predict method to trace execution
    original_predict = reranker_model.predict
    
    def traced_predict(pairs, *args, **kwargs):
        print(f"\n[TRACE] Candidates before rerank: {len(pairs)}")
        print(f"[TRACE] Pairs passed into CrossEncoder: {len(pairs)}")
        print(f"[TRACE] Sample Pair 1: {pairs[0][0][:50]}... -> {pairs[0][1][:50]}...")
        
        start_time = time.perf_counter()
        scores = original_predict(pairs, *args, **kwargs)
        end_time = time.perf_counter()
        
        print(f"[TRACE] Inference duration: {(end_time - start_time) * 1000:.2f} ms")
        print("[TRACE] Actual scores returned:")
        for i, score in enumerate(scores):
            print(f"  Pair {i} -> {score:.4f}")
            
        return scores
        
    reranker_model.predict = traced_predict
    
    print("\n==========================================================")
    print("STEP 2 & 3 — Verify Actual CrossEncoder Execution")
    print("==========================================================")
    
    uow = SQLAlchemyUnitOfWork(async_session_maker)
    service = RetrievalService(uow=uow)
    
    print("\n--- Running Query 1 ---")
    request1 = SearchRequest(query="What is this report about?")
    res1 = await service.retrieve(request1)
    
    print("\n--- Running Query 2 ---")
    request2 = SearchRequest(query="Summarize the main findings.")
    res2 = await service.retrieve(request2)
    
    print("\n==========================================================")
    print("STEP 5 — Leak Verification (100 Requests)")
    print("==========================================================")
    
    # Run 10 warm requests
    for _ in range(8):
        await service.retrieve(SearchRequest(query="What is this report about?"))
        
    rss_after_10 = get_process_rss_mb()
    print(f"Memory after 10 requests: {rss_after_10:.2f} MB")
    
    # Disable trace logging for the rest to avoid console spam
    reranker_model.predict = original_predict
    
    # Run remaining 90 warm requests
    for _ in range(90):
        await service.retrieve(SearchRequest(query="What is this report about?"))
        
    rss_after_100 = get_process_rss_mb()
    print(f"Memory after 100 requests: {rss_after_100:.2f} MB")
    
    if abs(rss_after_100 - rss_after_10) < 5.0:
        print("RESULT: Memory stabilized.")
    else:
        print("RESULT: Memory leak detected!")

if __name__ == "__main__":
    asyncio.run(verify_inference())
