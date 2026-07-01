
import asyncio
import asyncpg
import os
async def main():
    conn = await asyncpg.connect(os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/knowledge_db"))
    # Cascade will automatically clear chunks and chunk_embeddings
    await conn.execute("TRUNCATE TABLE documents CASCADE;")
    await conn.close()
asyncio.run(main())
        