from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
load_dotenv()

from knowledge_service.api.endpoints.knowledge import router as knowledge_router
from knowledge_service.api.endpoints.retrieval import router as retrieval_router
from knowledge_service.api.endpoints.chat import router as chat_router
from knowledge_service.api.endpoints.documents import router as documents_router
from knowledge_service.api.endpoints.progress import router as progress_router
from knowledge_service.core.models.model_manager import LocalModelManager
from knowledge_service.core.retrieval.bm25 import BM25IndexManager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Preload configured models on startup
    manager = LocalModelManager()
    await manager.preload()
    # Build BM25 in-memory index from all existing chunks in the DB
    bm25 = BM25IndexManager()
    await bm25.build_index()
    yield
    # Cleanup on shutdown
    await manager.shutdown()

app = FastAPI(title="Knowledge Service", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(knowledge_router, prefix="/api/v1/knowledge")
app.include_router(retrieval_router, prefix="/api/v1/knowledge")
app.include_router(chat_router, prefix="/api/v1")
app.include_router(documents_router, prefix="/api/v1")
app.include_router(progress_router, prefix="/api/v1/knowledge")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
