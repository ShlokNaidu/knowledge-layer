import asyncio
from sqlalchemy import text
from knowledge_service.infrastructure.database.session import async_session_maker
from knowledge_service.core.retrieval.bm25 import BM25IndexManager

async def reset_corpus():
    async with async_session_maker() as session:
        # Count before
        res = await session.execute(text("SELECT count(*) FROM documents"))
        docs_before = res.scalar()
        res = await session.execute(text("SELECT count(*) FROM chunks"))
        chunks_before = res.scalar()
        res = await session.execute(text("SELECT count(*) FROM embeddings"))
        emb_before = res.scalar()
        res = await session.execute(text("SELECT count(*) FROM knowledge_links"))
        links_before = res.scalar()
        
        # Delete data (order is important for foreign keys)
        await session.execute(text("DELETE FROM embeddings"))
        await session.execute(text("DELETE FROM knowledge_links"))
        await session.execute(text("DELETE FROM chunks"))
        await session.execute(text("DELETE FROM documents"))
        
        await session.commit()
        
        # Count after
        res = await session.execute(text("SELECT count(*) FROM documents"))
        docs_after = res.scalar()
        res = await session.execute(text("SELECT count(*) FROM chunks"))
        chunks_after = res.scalar()
        res = await session.execute(text("SELECT count(*) FROM embeddings"))
        emb_after = res.scalar()
        res = await session.execute(text("SELECT count(*) FROM knowledge_links"))
        links_after = res.scalar()

    # Rebuild BM25
    bm25 = BM25IndexManager()
    await bm25.build_index()
    bm25_corpus_size = len(bm25.corpus_chunks)
    
    print("=== CLEANUP REPORT ===")
    print(f"Documents deleted: {docs_before - docs_after}")
    print(f"Chunks deleted: {chunks_before - chunks_after}")
    print(f"Embeddings deleted: {emb_before - emb_after}")
    print(f"Knowledge Links deleted: {links_before - links_after}")
    print("---")
    print(f"Final Documents: {docs_after}")
    print(f"Final Chunks: {chunks_after}")
    print(f"Final Embeddings: {emb_after}")
    print(f"Final Knowledge Links: {links_after}")
    print(f"Final BM25 Corpus Size: {bm25_corpus_size}")
    print("Verification Status:", "SUCCESS" if (docs_after == 0 and chunks_after == 0 and emb_after == 0 and links_after == 0 and bm25_corpus_size == 0) else "FAILED")

if __name__ == "__main__":
    asyncio.run(reset_corpus())
