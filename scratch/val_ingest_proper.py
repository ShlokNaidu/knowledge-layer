"""
Proper ingestion script that:
1. Maps each file to the correct source_agent based on directory
2. Ingests all 13 documents
3. Captures returned doc IDs
4. Builds retrieval_dataset.json with actual document IDs
"""
import asyncio
import time
import json
import httpx
import subprocess
import os
from pathlib import Path

API_URL = "http://127.0.0.1:8000"

AGENT_TYPE_MAP = {
    "code": "CODE",
    "document_analysis": "DOCUMENT_ANALYSIS",
    "document_generator": "DOCUMENT_GENERATOR",
    "research": "RESEARCH",
    "visualization": "VISUALIZATION"
}

# Query to document mapping based on file content/type
# These are the 30 ground truth queries with the source FILE they should come from
# We will resolve file -> doc_id after ingestion
QUERY_FILE_MAP = [
    # Research documents
    {"query": "How will AI affect employment and blue collar workers?", "file": "Report_how_will_ai_affect_employment_20260624_164648.json"},
    {"query": "What is the economic impact of AI adoption on businesses?", "file": "Report_how_will_ai_affect_employment_20260624_164648.json"},
    {"query": "Summarize the AI employment research findings", "file": "Report_how_will_ai_affect_employment_20260624_164648.json"},
    {"query": "What are the risks associated with AI automation?", "file": "Report_how_will_ai_affect_employment_20260624_164648.json"},
    {"query": "What is the impact of AI on global employment?", "file": "Report_What_is_the_impact_of_using_ai_20260629_164446.json"},
    {"query": "What does the research say about AI transforming industries?", "file": "Report_What_is_the_impact_of_using_ai_20260629_164446.json"},
    {"query": "Give me the executive summary of the AI impact report", "file": "Report_What_is_the_impact_of_using_ai_20260629_164446.json"},
    {"query": "Summarize the detailed research report on AI", "file": "Report_create_me_detailed_research_on_20260625_112353.json"},
    {"query": "What are the key findings from the AI research study?", "file": "Report_create_me_detailed_research_on_20260625_112353.json"},
    {"query": "What trends were identified in the AI research?", "file": "Report_create_me_detailed_research_on_20260625_112353.json"},
    # Code documents
    {"query": "Show me code for API rate limiting in Node.js", "file": "response_1.json"},
    {"query": "How do I implement express rate limiting middleware?", "file": "response_1.json"},
    {"query": "Give me the backend implementation using express", "file": "response_1.json"},
    {"query": "Show me the second code technical implementation", "file": "response_2.json"},
    {"query": "What was the second JavaScript backend implementation?", "file": "response_2.json"},
    # Document analysis documents
    {"query": "What is the Finance Bill 2026 about?", "file": "output_1.json"},
    {"query": "Summarize the financial document analysis", "file": "output_1.json"},
    {"query": "What is the document category of the analyzed document?", "file": "output_2.json"},
    {"query": "What are the extracted tables from the document?", "file": "output_2.json"},
    {"query": "What insights were discovered from the document analysis?", "file": "output_3.json"},
    # Document generator documents
    {"query": "What are the sections in the generated document?", "file": "doc_1d024c512d1a.json"},
    {"query": "Give me the outline of the generated report", "file": "doc_1d024c512d1a.json"},
    {"query": "What is the second generated document about?", "file": "doc_0fe25720e2c3.json"},
    {"query": "Show me the table of contents of the generated document", "file": "doc_1e1dd69abfce.json"},
    {"query": "What visuals are included in the generated document?", "file": "doc_1e1dd69abfce.json"},
    # Visualization documents
    {"query": "What does the visualization report contain?", "file": "a83ba76e-d20e-403a-97f7-b563fc3e602b_report.json"},
    {"query": "Summarize the data analysis report with charts", "file": "a83ba76e-d20e-403a-97f7-b563fc3e602b_report.json"},
    {"query": "What is the title of the visualization template?", "file": "a76e738f-30b8-4d28-9e86-c27512c889d7_report.json"},
    {"query": "What template was used for the data visualization?", "file": "a76e738f-30b8-4d28-9e86-c27512c889d7_report.json"},
    {"query": "Show me the source material for the visualization", "file": "a76e738f-30b8-4d28-9e86-c27512c889d7_report.json"},
]

async def ingest_all():
    client = httpx.AsyncClient(timeout=httpx.Timeout(None))
    file_to_doc_id = {}  # filename -> doc_id
    
    input_dir = Path("task2.5_inputs")
    
    for dir_name, source_agent in AGENT_TYPE_MAP.items():
        agent_dir = input_dir / dir_name
        if not agent_dir.exists():
            continue
            
        for fpath in sorted(agent_dir.glob("*.json")):
            payload = json.loads(fpath.read_text(encoding="utf-8"))
            
            # Inject source_agent so the correct adapter is selected
            payload["source_agent"] = source_agent
            
            print(f"Ingesting [{source_agent}] {fpath.name}...")
            
            t0 = time.perf_counter()
            res = await client.post(f"{API_URL}/api/v1/knowledge/ingest", json={"payload": payload})
            t1 = time.perf_counter()
            
            if res.status_code == 200:
                doc_id = res.json().get("id")
                file_to_doc_id[fpath.name] = doc_id
                print(f"  -> doc_id={doc_id} time={t1-t0:.2f}s")
            else:
                print(f"  -> ERROR: {res.status_code} {res.text[:100]}")
                
    await client.aclose()
    return file_to_doc_id

def build_retrieval_dataset(file_to_doc_id):
    dataset = []
    for item in QUERY_FILE_MAP:
        doc_id = file_to_doc_id.get(item["file"])
        if not doc_id:
            print(f"WARNING: No doc_id found for {item['file']}")
        dataset.append({
            "query": item["query"],
            "expected_file": item["file"],
            "expected_doc_id": doc_id
        })
    
    Path("scratch/retrieval_dataset.json").write_text(json.dumps(dataset, indent=2))
    print(f"\nBuilt retrieval_dataset.json with {len(dataset)} queries")
    print(f"File->DocID mapping: {json.dumps(file_to_doc_id, indent=2)}")

async def main():
    print("Starting API...")
    env = os.environ.copy()
    env["PYTHONPATH"] = "."
    api_proc = subprocess.Popen(
        ["uv", "run", "uvicorn", "knowledge_service.api.main:app", "--port", "8000"],
        env=env,
        stdout=open("scratch/api_ingest2.log", "w"),
        stderr=subprocess.STDOUT
    )
    
    print("Wiping DB...")
    import asyncpg
    conn = await asyncpg.connect("postgresql://postgres:postgres@localhost:5432/knowledge_db")
    await conn.execute("TRUNCATE TABLE documents CASCADE;")
    await conn.close()
    
    time.sleep(45)  # Wait for cold start
    
    try:
        file_to_doc_id = await ingest_all()
        build_retrieval_dataset(file_to_doc_id)
        
        # Save the mapping for later reference
        Path("scratch/file_to_doc_id.json").write_text(json.dumps(file_to_doc_id, indent=2))
        print("\nDone. Saved file_to_doc_id.json")
    finally:
        api_proc.terminate()
        api_proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
