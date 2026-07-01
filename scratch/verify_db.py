import asyncio
from knowledge_service.infrastructure.database.session import async_session_maker
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
from knowledge_service.core.retrieval.bm25 import BM25IndexManager

async def main():
    uow = SQLAlchemyUnitOfWork(async_session_maker)
    async with uow:
        docs = await uow.documents.list(0, 100)
        chunks = await uow.chunks.list(0, 1000)
        embs = await uow.embeddings.list(0, 1000)
        print(f"Document count: {len(docs)}")
        print(f"Chunk count: {len(chunks)}")
        print(f"Embedding count: {len(embs)}")
        
        bm25_manager = BM25IndexManager()
        await bm25_manager.build_index()
        print(f"BM25 corpus size: {len(bm25_manager.corpus_chunks)}")
        
        if docs:
            d = docs[0]
            print("\nExample Document:")
            print(f"ID: {d.knowledge_id}")
            print(f"Title: {d.title}")
            print(f"Agent: {d.source_agent.name if d.source_agent else 'Unknown'}")
            
            doc_chunks = [c for c in chunks if c.document_id == d.knowledge_id]
            print(f"Number of chunks: {len(doc_chunks)}")

if __name__ == "__main__":
    asyncio.run(main())
