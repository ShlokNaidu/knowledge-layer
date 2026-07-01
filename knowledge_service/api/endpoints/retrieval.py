from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any
from uuid import UUID

from knowledge_service.domain.models.search import SearchRequest
from knowledge_service.services.retrieval import RetrievalService
from knowledge_service.domain.interfaces.uow import UnitOfWork
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
from knowledge_service.infrastructure.database.session import async_session_maker

router = APIRouter()

def get_uow() -> UnitOfWork:
    return SQLAlchemyUnitOfWork(async_session_maker)

def get_retrieval_service(uow: UnitOfWork = Depends(get_uow)) -> RetrievalService:
    return RetrievalService(
        uow=uow,
        embedding_provider=None
    )

@router.post("/retrieve")
async def retrieve_context(
    request: SearchRequest,
    service: RetrievalService = Depends(get_retrieval_service)
):
    try:
        result = await service.retrieve(request)
        return {"context": result.assembled_prompt, "metadata": result.metadata}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/retrieve/debug")
async def retrieve_debug(
    request: SearchRequest,
    service: RetrievalService = Depends(get_retrieval_service)
):
    import time
    try:
        execution_id = getattr(request, "request_id", None) or "debug"
        start_time = time.perf_counter()
        
        # 1. Parse
        context = service.parser.parse(request.model_dump())
        parsed_filters = context.filters
        
        # 2. Embedding
        embed_start = time.perf_counter()
        embed_res = await service.embedding_provider.embed(context.semantic_query)
        embed_latency = (time.perf_counter() - embed_start) * 1000
        context.query_embedding = embed_res.embedding
        
        # 3. Dense & Sparse
        dense_candidates = []
        sparse_candidates = []
        hybrid_candidates = []
        
        retriever_start = time.perf_counter()
        if context.strategy == "dense":
            dense_candidates = await service.factory.get_retriever("dense").retrieve(context)
            results = dense_candidates
        elif context.strategy == "sparse":
            sparse_candidates = await service.factory.get_retriever("sparse").retrieve(context)
            results = sparse_candidates
        else: # hybrid
            dense_candidates = await service.factory.get_retriever("dense").retrieve(context)
            sparse_candidates = await service.factory.get_retriever("sparse").retrieve(context)
            hybrid_retriever = service.factory.get_retriever("hybrid")
            results = await hybrid_retriever.retrieve(context)
            hybrid_candidates = results
            
        retriever_latency = (time.perf_counter() - retriever_start) * 1000
        
        # 4. Dedup
        results = service.dedup.deduplicate(results)
        pre_rerank_candidates = [r.model_dump(mode='json') for r in results]
        
        # 5. Rerank
        rerank_start = time.perf_counter()
        results = await service.reranker.rerank(context, results)
        rerank_latency = (time.perf_counter() - rerank_start) * 1000
        post_rerank_candidates = [r.model_dump(mode='json') for r in results]
        
        # 6. Relationship Expansion
        async with service.uow:
            from knowledge_service.core.context_assembly.expander import RelationshipExpander
            expander = RelationshipExpander(service.uow.relationships, service.uow.documents)
            results = await expander.expand(results)
            
        post_expansion_candidates = [r.model_dump(mode='json') for r in results]
        
        # 7. Context Assembly & Budget
        assembled_results = service.assembler.assemble(results)
        budgeted_results = service.budget_manager.trim(assembled_results)
        final_prompt = service.formatter.format(budgeted_results)
        
        total_latency = (time.perf_counter() - start_time) * 1000
        
        return {
            "query": request.query,
            "rewritten_query": context.semantic_query,
            "parsed_filters": parsed_filters,
            "strategy": request.strategy,
            "embedding_dimension": len(context.query_embedding),
            "dense_candidates": [r.model_dump(mode='json') for r in dense_candidates],
            "sparse_candidates": [r.model_dump(mode='json') for r in sparse_candidates],
            "hybrid_candidates": [r.model_dump(mode='json') for r in hybrid_candidates],
            "pre_rerank_candidates": pre_rerank_candidates,
            "post_rerank_candidates": post_rerank_candidates,
            "post_expansion_candidates": post_expansion_candidates,
            "returned_context": final_prompt,
            "latencies": {
                "embedding_latency_ms": embed_latency,
                "retriever_latency_ms": retriever_latency,
                "reranker_latency_ms": rerank_latency,
                "total_latency_ms": total_latency
            }
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
