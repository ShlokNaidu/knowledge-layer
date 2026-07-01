from contextlib import asynccontextmanager
from fastapi import FastAPI
from knowledge_service.api.endpoints.knowledge import router as knowledge_router
from knowledge_service.api.endpoints.retrieval import router as retrieval_router
from knowledge_service.core.models.model_manager import LocalModelManager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Preload configured models on startup
    manager = LocalModelManager()
    await manager.preload()
    yield
    # Cleanup on shutdown
    await manager.shutdown()

app = FastAPI(title="Knowledge Service", lifespan=lifespan)

app.include_router(knowledge_router, prefix="/api/v1/knowledge")
app.include_router(retrieval_router, prefix="/api/v1/knowledge")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
