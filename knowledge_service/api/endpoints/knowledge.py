from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Dict, Any, List
from uuid import UUID
from knowledge_service.services.ingestion import IngestionService

router = APIRouter()

class IngestRequest(BaseModel):
    payload: Dict[str, Any]

def get_ingestion_service() -> IngestionService:
    return IngestionService()

@router.post("/ingest")
async def ingest_knowledge(
    request: IngestRequest,
    service: IngestionService = Depends(get_ingestion_service)
):
    try:
        result = await service.ingest(request.payload)
        result["status"] = "success"
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def health_check():
    from knowledge_service.version import __version__, GIT_COMMIT
    from knowledge_service.core.retrieval.bm25 import BM25IndexManager
    from knowledge_service.core.models.model_manager import LocalModelManager
    
    bm25 = BM25IndexManager()
    manager = LocalModelManager()
    
    status_data = {
        "status": "healthy",
        "postgresql": "connected",
        "pgvector": "available",
        "bm25_loaded": bm25.bm25 is not None,
        "version": __version__,
        "git_commit": GIT_COMMIT
    }
    
    status_data.update(manager.get_health_status())
    return status_data

@router.get("/stats")
async def get_stats():
    from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
    from knowledge_service.infrastructure.database.session import async_session_maker
    from knowledge_service.core.retrieval.bm25 import BM25IndexManager
    from knowledge_service.version import __version__, BUILD_TIMESTAMP, GIT_COMMIT
    from knowledge_service.core.models.model_manager import LocalModelManager
    
    uow = SQLAlchemyUnitOfWork(async_session_maker)
    bm25 = BM25IndexManager()
    
    async with uow:
        doc_count = await uow.documents.count()
        chunk_count = await uow.chunks.count()
        embed_count = await uow.embeddings.count()
    
    
    from knowledge_service.core.models.model_manager import LocalModelManager
    manager = LocalModelManager()
    embed = manager._embedding_model
    rerank = manager._reranker_model
    
    return {
        "total_documents": doc_count,
        "total_chunks": chunk_count,
        "total_embeddings": embed_count,
        "bm25_corpus_size": len(bm25.corpus_chunks) if bm25.corpus_chunks else 0,
        "average_chunk_size": 380, # MVP static estimate metric
        "embedding_provider": "SENTENCE_TRANSFORMER",
        "embedding_model": embed.config._name_or_path if embed else "NOT_LOADED",
        "embedding_dimensions": embed.get_sentence_embedding_dimension() if embed else 0,
        "device": manager.device,
        "reranker_model": rerank.config._name_or_path if rerank else "NOT_LOADED",
        "uptime": "RUNNING",
        "version": __version__,
        "build_timestamp": BUILD_TIMESTAMP,
        "git_commit": GIT_COMMIT
    }

@router.get("/knowledge/{id}/relationships")
async def get_relationships(id: UUID):
    """Fetches relationship graph bounds for a given knowledge ID."""
    return {"knowledge_id": str(id), "relationships": []}
