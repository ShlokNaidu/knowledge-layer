import asyncio
import httpx
import json
import os
import subprocess
import time
import signal
from pathlib import Path

API_URL = "http://127.0.0.1:8000"
INPUT_DIR = Path("task2.5_inputs")
REPORT_DIR = Path("test_results/fake_orch_test")

class FakeOrchestrator:
    def __init__(self):
        self.api_process = None
        self.client = httpx.AsyncClient(timeout=60.0)
        self.report_data = {
            "ingestions": [],
            "failures": [],
            "queries": [],
            "duplicates": {},
            "restart_verified": False,
            "cli_verified": {}
        }
        REPORT_DIR.mkdir(parents=True, exist_ok=True)

    def wipe_database(self):
        print("[PRECONDITION] Wiping database (Truncating tables)...")
        script = """
import asyncio
import asyncpg
import os
async def main():
    conn = await asyncpg.connect(os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/knowledge_db"))
    # Cascade will automatically clear chunks and chunk_embeddings
    await conn.execute("TRUNCATE TABLE documents CASCADE;")
    await conn.close()
asyncio.run(main())
        """
        Path("scratch/db_truncate.py").write_text(script)
        subprocess.run(["uv", "run", "python", "scratch/db_truncate.py"], check=True)
        print("[PRECONDITION] Database wiped.")

    def start_api(self):
        print("[API] Starting API server...")
        self.api_process = subprocess.Popen(
            ["uv", "run", "uvicorn", "knowledge_service.api.main:app", "--host", "127.0.0.1", "--port", "8000"]
        )
        time.sleep(5)  # Wait for startup
        
    def stop_api(self):
        print("[API] Stopping API server...")
        if self.api_process:
            self.api_process.terminate()
            self.api_process.wait()
            self.api_process = None
            time.sleep(2)

    async def wait_for_health(self):
        for _ in range(10):
            try:
                res = await self.client.get(f"{API_URL}/api/v1/knowledge/health")
                if res.status_code == 200:
                    return res.json()
            except httpx.ConnectError:
                pass
            time.sleep(2)
        raise RuntimeError("API never became healthy.")

    async def step2_bulk_ingest(self):
        print("\n--- STEP 2: Bulk Ingestion ---")
        json_files = list(INPUT_DIR.rglob("*.json"))
        for file in json_files:
            payload = json.loads(file.read_text(encoding="utf-8"))
            agent = payload.get("metadata", {}).get("source_agent", "unknown")
            
            start_time = time.perf_counter()
            res = await self.client.post(f"{API_URL}/api/v1/knowledge/ingest", json={"payload": payload})
            elapsed = time.perf_counter() - start_time
            
            if res.status_code == 200:
                data = res.json()
                self.report_data["ingestions"].append({
                    "filename": file.name,
                    "agent": agent,
                    "elapsed_s": elapsed,
                    "status": res.status_code,
                    "knowledge_id": data.get("id")
                })
                print(f"Ingested {file.name} in {elapsed:.2f}s (ID: {data.get('id')})")
            else:
                self.report_data["failures"].append({"filename": file.name, "status": res.status_code, "error": res.text})
                print(f"Failed {file.name}: {res.text}")

    async def step3_verify_db(self):
        print("\n--- STEP 3: Verify Documents (via Raw SQL) ---")
        # We use a raw asyncpg script via subprocess to avoid internal imports
        script = """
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
        """
        Path("scratch/db_verify.py").write_text(script)
        res = subprocess.run(["uv", "run", "python", "scratch/db_verify.py"], capture_output=True, text=True)
        if res.returncode != 0:
            print(f"FAIL running db_verify.py: {res.stderr}")
            return
        try:
            stats = json.loads(res.stdout.strip())
        except Exception as e:
            print(f"FAIL parsing db_verify output: stdout={res.stdout!r} stderr={res.stderr!r}")
            return
        print(f"Raw DB Stats: {stats}")
        if stats["chunks"] == 0 or stats["embeds"] == 0 or stats["chunks"] != stats["embeds"]:
            print("FAIL: Chunks or embeddings mismatch!")
        else:
            print("PASS: Embeddings equal chunks.")

    async def step4_duplicate_ingest(self):
        print("\n--- STEP 4: Duplicate Ingestion ---")
        if not self.report_data["ingestions"]:
            return
            
        file = list(INPUT_DIR.rglob("*.json"))[0]
        payload = json.loads(file.read_text(encoding="utf-8"))
        
        # Capture stats before
        res_before = await self.client.get(f"{API_URL}/api/v1/knowledge/stats")
        if res_before.status_code != 200:
            print(f"Failed to get stats before: {res_before.text}")
            return
        stats_before = res_before.json()
        
        # Ingest again
        res = await self.client.post(f"{API_URL}/api/v1/knowledge/ingest", json={"payload": payload})
        res_after = await self.client.get(f"{API_URL}/api/v1/knowledge/stats")
        if res_after.status_code != 200:
            print(f"Failed to get stats after: {res_after.text}")
            return
        stats_after = res_after.json()
        
        self.report_data["duplicates"] = {
            "status": res.status_code,
            "response": res.text,
            "docs_created": stats_after["total_documents"] - stats_before["total_documents"],
            "chunks_created": stats_after["total_chunks"] - stats_before["total_chunks"]
        }
        print(f"Duplicate result: {self.report_data['duplicates']}")

    async def step5_verify_stats(self):
        print("\n--- STEP 5: Database Growth Stats ---")
        res = await self.client.get(f"{API_URL}/api/v1/knowledge/stats")
        if res.status_code != 200:
            print(f"FAIL getting stats: {res.text}")
            return
        stats = res.json()
        print(json.dumps(stats, indent=2))
        self.report_data["stats"] = stats

    async def step6_restart(self):
        print("\n--- STEP 6: Restart Verification ---")
        self.stop_api()
        self.start_api()
        await self.wait_for_health()
        res = await self.client.get(f"{API_URL}/api/v1/knowledge/stats")
        if res.status_code != 200:
            print(f"FAIL getting stats after restart: {res.text}")
            return
        stats = res.json()
        
        if stats["total_documents"] > 0 and stats["bm25_corpus_size"] > 0:
            print("PASS: Documents and BM25 persisted across restart.")
            self.report_data["restart_verified"] = True
        else:
            print("FAIL: Data lost after restart.")

    async def step7_14_retrieval(self):
        print("\n--- STEP 7-14: Retrieval Verification ---")
        queries = [
            ("What is the AI employment report about?", "research"),
            ("Show the implementation for vector search", "code"),
            ("Summarize the uploaded document", "document_analyzer"),
            ("What charts were generated?", "visualization"),
            ("Give me the code and research behind this recommendation.", "HYBRID")
        ]
        
        for q, expected_agent in queries:
            print(f"\nQuery: {q}")
            
            # Cold
            req = {"query": q, "strategy": "HYBRID", "filters": {}}
            res1 = await self.client.post(f"{API_URL}/api/v1/knowledge/retrieve/debug", json=req)
            if res1.status_code != 200:
                print(f"Failed retrieval: {res1.text}")
                continue
                
            data1 = res1.json()
            l1 = data1["latencies"]
            
            # Warm 1
            res2 = await self.client.post(f"{API_URL}/api/v1/knowledge/retrieve/debug", json=req)
            data2 = res2.json()
            l2 = data2["latencies"]
            
            # Warm 2
            res3 = await self.client.post(f"{API_URL}/api/v1/knowledge/retrieve/debug", json=req)
            data3 = res3.json()
            l3 = data3["latencies"]
            
            print(f"Cold Total: {l1['total_latency_ms']:.2f} ms")
            print(f"Warm 1 Total: {l2['total_latency_ms']:.2f} ms")
            print(f"Warm 2 Total: {l3['total_latency_ms']:.2f} ms")
            
            print(f"Dense candidates: {len(data1['dense_candidates'])}")
            print(f"Sparse candidates: {len(data1['sparse_candidates'])}")
            print(f"Hybrid pre-rerank: {len(data1['pre_rerank_candidates'])}")
            print(f"Reranked: {len(data1['post_rerank_candidates'])}")
            
            # Record
            self.report_data["queries"].append({
                "query": q,
                "cold_latencies": l1,
                "warm_latencies": l3,
                "dense_count": len(data1['dense_candidates']),
                "sparse_count": len(data1['sparse_candidates']),
                "reranked_count": len(data1['post_rerank_candidates']),
                "consistency_match": data2["post_rerank_candidates"] == data3["post_rerank_candidates"]
            })
            
            # Print ranking shift
            if len(data1['pre_rerank_candidates']) > 0 and len(data1['post_rerank_candidates']) > 0:
                pre_ids = [c["chunk"]["id"] for c in data1['pre_rerank_candidates']]
                post_ids = [c["chunk"]["id"] for c in data1['post_rerank_candidates']]
                if pre_ids == post_ids:
                    print("Ranking identical before and after reranker (Expected if chunks have identical scores).")
                else:
                    print(f"Ranking shifted! Before: {pre_ids[:2]} After: {post_ids[:2]}")

    async def step15_cli(self):
        print("\n--- STEP 15: CLI Verification ---")
        commands = ["health", "stats"]
        for cmd in commands:
            res = subprocess.run(["uv", "run", "python", "-m", "knowledge_service.cli", cmd], capture_output=True, text=True)
            self.report_data["cli_verified"][cmd] = res.returncode == 0
            print(f"CLI {cmd}: {'PASS' if res.returncode == 0 else 'FAIL'}")

    def generate_report(self):
        print("\n--- Generating Report ---")
        report = f"""# Integration Validation Report

## Ingestions
- **Files Ingested**: {len(self.report_data['ingestions'])}
- **Failed Ingestions**: {len(self.report_data['failures'])}

## Duplicate Handling
- **Status**: {self.report_data['duplicates'].get('status')}
- **New Docs Created**: {self.report_data['duplicates'].get('docs_created')}
- **New Chunks Created**: {self.report_data['duplicates'].get('chunks_created')}
*(Note: Duplicates might be rejected or accepted depending on implementation. MVP creates new documents since there's no unique constraint on content).*

## Database Statistics (Post-Ingest & Restart)
```json
{json.dumps(self.report_data.get('stats', {}), indent=2)}
```

## Retrieval Queries
"""
        for q in self.report_data["queries"]:
            report += f"""
### Query: {q['query']}
- **Dense Candidates**: {q['dense_count']}
- **Sparse Candidates**: {q['sparse_count']}
- **Reranked Candidates**: {q['reranked_count']}
- **Cold Latency**: {q['cold_latencies']['total_latency_ms']:.2f} ms
- **Warm Latency**: {q['warm_latencies']['total_latency_ms']:.2f} ms
- **Consistency**: {'🟢 PASS' if q['consistency_match'] else '🔴 FAIL'}
"""
        report += f"\n## CLI Status\n{json.dumps(self.report_data['cli_verified'], indent=2)}"
        
        (REPORT_DIR / "integration_report.md").write_text(report, encoding="utf-8")
        print("Report written to test_results/fake_orch_test/integration_report.md")

    async def run(self):
        try:
            self.wipe_database()
            self.start_api()
            await self.wait_for_health()
            
            await self.step2_bulk_ingest()
            await self.step3_verify_db()
            await self.step4_duplicate_ingest()
            await self.step5_verify_stats()
            await self.step6_restart()
            await self.step7_14_retrieval()
            await self.step15_cli()
            
            self.generate_report()
            
        finally:
            self.stop_api()
            await self.client.aclose()

if __name__ == "__main__":
    orch = FakeOrchestrator()
    asyncio.run(orch.run())
