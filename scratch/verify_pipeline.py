import asyncio
from knowledge_service.services.ingestion import IngestionService
import json
import os

async def main():
    print("Testing Ingestion Pipeline...")
    ingestor = IngestionService()
    
    fixture_path = os.path.join("tests", "fixtures", "research", "Report_how_will_ai_affect_employment_20260624_164648.json")
    with open(fixture_path, "r", encoding="utf-8") as f:
        payload = json.load(f)
        
    try:
        await ingestor.ingest(payload)
        print("Ingestion succeeded!")
    except Exception as e:
        print(f"Ingestion failed: {type(e).__name__}: {e}")

if __name__ == "__main__":
    asyncio.run(main())
