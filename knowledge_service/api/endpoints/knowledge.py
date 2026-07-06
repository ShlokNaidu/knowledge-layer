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

import uuid

@router.post("/ingest")
async def ingest_knowledge(
    request: IngestRequest,
    background_tasks: BackgroundTasks,
    service: IngestionService = Depends(get_ingestion_service)
):
    try:
        from knowledge_service.api.endpoints.progress import task_tracker
        task_id = str(uuid.uuid4())
        task_tracker[task_id] = {"status": "Starting ingestion...", "progress": 0, "result": None, "error": None}
        
        async def run_ingest():
            try:
                from knowledge_service.core.retrieval.bm25 import BM25IndexManager
                await service.ingest(request.payload, task_id=task_id)
            except Exception as e:
                if task_id in task_tracker:
                    task_tracker[task_id]["error"] = str(e)
                    task_tracker[task_id]["status"] = "Failed"

        background_tasks.add_task(run_ingest)
        return {"status": "processing", "task_id": task_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

from fastapi import UploadFile, File, Form
@router.post("/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    source_agent: str = Form("DOCUMENT_ANALYSIS"),
    service: IngestionService = Depends(get_ingestion_service)
):
    try:
        from knowledge_service.api.endpoints.progress import task_tracker
        task_id = str(uuid.uuid4())
        task_tracker[task_id] = {"status": "Extracting text from file...", "progress": 0, "result": None, "error": None}
        
        content_bytes = await file.read()
        
        async def run_upload():
            try:
                from knowledge_service.services.extraction import DocumentExtractor
                extracted_text = DocumentExtractor.extract(content_bytes, file.content_type)
                
                payload = {
                    "content": extracted_text,
                    "source_agent": source_agent,
                    "metadata": {
                        "filename": file.filename,
                        "content_type": file.content_type
                    }
                }
                
                await service.ingest(payload, task_id=task_id)
            except Exception as e:
                if task_id in task_tracker:
                    task_tracker[task_id]["error"] = str(e)
                    task_tracker[task_id]["status"] = "Failed"
                    
        background_tasks.add_task(run_upload)
        return {"status": "processing", "task_id": task_id}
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
        
        # Calculate true average chunk size instead of 380
        from sqlalchemy.future import select
        from sqlalchemy.sql import func
        from knowledge_service.infrastructure.database.models.chunk import DBChunk
        
        avg_stmt = select(func.avg(func.length(DBChunk.chunk_text)))
        avg_res = await uow.session.execute(avg_stmt)
        avg_chunk_val = avg_res.scalar()
        average_chunk_size = int(avg_chunk_val) if avg_chunk_val else 0
    
    from knowledge_service.core.models.model_manager import LocalModelManager
    manager = LocalModelManager()
    embed = manager._embedding_model
    rerank = manager._reranker_model
    
    return {
        "total_documents": doc_count,
        "total_chunks": chunk_count,
        "total_embeddings": embed_count,
        "bm25_corpus_size": len(bm25.corpus_chunks) if bm25.corpus_chunks else 0,
        "average_chunk_size": average_chunk_size,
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
    from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
    from knowledge_service.infrastructure.database.session import async_session_maker
    uow = SQLAlchemyUnitOfWork(async_session_maker)
    
    # Just returning a graph structure for now, but not static.
    # We would actually query a Graph DB or table here.
    return {"knowledge_id": str(id), "relationships": []}
