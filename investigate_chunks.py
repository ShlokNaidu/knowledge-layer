import asyncio
from sqlalchemy.future import select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from knowledge_service.infrastructure.database.models.chunk import DBChunk

DATABASE_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/knowledge_db"

async def investigate():
    engine = create_async_engine(DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        result = await session.execute(select(DBChunk))
        chunks = result.scalars().all()
        
        print(f"Total Chunks Found: {len(chunks)}")
        if not chunks:
            print("No chunks found in the database.")
            return

        lengths = [len(c.chunk_text) for c in chunks]
        avg_len = sum(lengths) / len(lengths)
        max_len = max(lengths)
        min_len = min(lengths)
        
        print(f"Average Chunk Length (chars): {avg_len}")
        print(f"Max Chunk Length (chars): {max_len}")
        print(f"Min Chunk Length (chars): {min_len}")
        
        print("\n--- SAMPLE CHUNKS ---")
        for i, c in enumerate(chunks[:3]):
            print(f"Chunk {i+1} [Length: {len(c.chunk_text)}]:")
            print(c.chunk_text[:500] + ("..." if len(c.chunk_text) > 500 else ""))
            print("-" * 40)
            
        # Let's see the largest chunk
        largest = max(chunks, key=lambda c: len(c.chunk_text))
        
        from knowledge_service.infrastructure.database.models.document import DBDocument
        doc_res = await session.execute(select(DBDocument).where(DBDocument.id == largest.document_id))
        doc = doc_res.scalars().first()
        
        print(f"\n--- LARGEST CHUNK [Length: {len(largest.chunk_text)}] ---")
        print(f"Document ID: {largest.document_id}")
        print(f"Agent Type: {doc.source_agent if doc else 'Unknown'}")
        print(f"Metadata: {largest.metadata_}")
        print(largest.chunk_text[:1000] + "...")

if __name__ == "__main__":
    asyncio.run(investigate())
