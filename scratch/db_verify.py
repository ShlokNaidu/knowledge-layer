
import asyncio
import asyncpg
import json
import os
async def main():
    conn = await asyncpg.connect(os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/knowledge_db"))
    docs = await conn.fetch("SELECT id FROM documents")
    chunks = await conn.fetch("SELECT id FROM chunks")
    embeds = await conn.fetch("SELECT id FROM embeddings")
    print(json.dumps({"docs": len(docs), "chunks": len(chunks), "embeds": len(embeds)}))
    await conn.close()
asyncio.run(main())
        