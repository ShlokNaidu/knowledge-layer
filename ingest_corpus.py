import os
import json
import asyncio
import httpx
from pathlib import Path

BASE_URL = "http://127.0.0.1:8000"

async def ingest_corpus():
    base_dir = Path(r"c:\Users\user\Desktop\knowledge\task2.5_inputs")
    
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=120.0) as client:
        # Wait for server
        for i in range(60):
            try:
                resp = await client.get("/api/v1/knowledge/health")
                if resp.status_code == 200:
                    break
            except Exception:
                await asyncio.sleep(1)
        
        count = 0
        for json_file in base_dir.rglob("*.json"):
            with open(json_file, "r", encoding="utf-8") as f:
                payload = json.load(f)
            
            # The endpoints in knowledge service accept exactly the payloads in the task2.5_inputs directory
            resp = await client.post("/api/v1/ingest", json=payload)
            if resp.status_code == 200:
                print(f"Ingested {json_file.name}")
                count += 1
            else:
                print(f"Failed to ingest {json_file.name}: {resp.text}")
                
        print(f"Total ingested: {count}")

if __name__ == "__main__":
    asyncio.run(ingest_corpus())
