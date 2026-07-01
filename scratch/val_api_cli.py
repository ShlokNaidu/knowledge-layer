import asyncio
import httpx
import json
import subprocess
import os
import time
from pathlib import Path

API_URL = "http://127.0.0.1:8000"

async def wait_for_api(max_wait=60):
    async with httpx.AsyncClient() as c:
        for _ in range(max_wait):
            try:
                r = await c.get(f"{API_URL}/api/v1/knowledge/health", timeout=2)
                if r.status_code == 200:
                    return True
            except:
                pass
            await asyncio.sleep(1)
    return False

async def test_api_endpoints():
    client = httpx.AsyncClient(timeout=30.0)
    results = {}
    
    # 1. Health
    res = await client.get(f"{API_URL}/api/v1/knowledge/health")
    results["health"] = {"status": res.status_code, "schema_valid": "status" in res.json()}
    
    # 2. Stats
    res = await client.get(f"{API_URL}/api/v1/knowledge/stats")
    results["stats"] = {"status": res.status_code, "schema_valid": "total_documents" in res.json()}
    
    # 3. Retrieve
    payload = {"query": "test query", "limit": 1}
    res = await client.post(f"{API_URL}/api/v1/knowledge/retrieve", json=payload)
    results["retrieve"] = {"status": res.status_code, "schema_valid": isinstance(res.json(), list)}
    
    # 4. Retrieve Debug
    res = await client.post(f"{API_URL}/api/v1/knowledge/retrieve/debug", json=payload)
    results["retrieve_debug"] = {"status": res.status_code, "schema_valid": "post_rerank_candidates" in res.json()}
    
    # 5. Ingest (invalid payload to test schema validation)
    res = await client.post(f"{API_URL}/api/v1/knowledge/ingest", json={"bad": "payload"})
    results["ingest_validation"] = {"status": res.status_code, "is_422": res.status_code == 422}
    
    await client.aclose()
    return results

def test_cli():
    commands = ["retrieve", "health", "stats", "ingest", "delete", "benchmark", "reindex"]
    cli_results = {}
    
    env = os.environ.copy()
    env["PYTHONPATH"] = "."
    
    for cmd in commands:
        if cmd == "retrieve":
            args = ["uv", "run", "python", "-m", "knowledge_service.cli", "retrieve", "test query"]
        else:
            args = ["uv", "run", "python", "-m", "knowledge_service.cli", cmd]
            
        res = subprocess.run(args, capture_output=True, text=True, env=env)
        
        if res.returncode == 0:
            status = "VERIFIED"
        elif "invalid choice" in res.stderr:
            status = "NOT_IN_MVP"
        else:
            status = "FAILED"
            
        cli_results[cmd] = {
            "exit_code": res.returncode,
            "status": status,
            "stderr_snippet": res.stderr[:100] if res.stderr else ""
        }
    return cli_results

async def main():
    print("Starting API...")
    env = os.environ.copy()
    env["PYTHONPATH"] = "."
    api_proc = subprocess.Popen(
        ["uv", "run", "uvicorn", "knowledge_service.api.main:app", "--port", "8000"],
        env=env,
        stdout=open("scratch/api_cli_test.log", "w"),
        stderr=subprocess.STDOUT
    )
    
    print("Waiting for API to be ready...")
    ready = await wait_for_api(max_wait=90)
    if not ready:
        print("ERROR: API failed to start!")
        api_proc.terminate()
        return
    print("API is ready.")
    
    try:
        print("Testing API endpoints...")
        api_res = await test_api_endpoints()
        
        print("Testing CLI commands...")
        cli_res = test_cli()
        
        results = {
            "api_validation": api_res,
            "cli_validation": cli_res
        }
        
        Path("scratch/val_api_cli_results.json").write_text(json.dumps(results, indent=2))
        print("Done. Results in scratch/val_api_cli_results.json")
        
        # Print summary
        print("\n=== API Endpoints ===")
        for ep, d in api_res.items():
            ok = "✅" if d["status"] in [200, 422] else "❌"
            print(f"  {ok} {ep}: HTTP {d['status']}")
        print("\n=== CLI Commands ===")
        for cmd, d in cli_res.items():
            icon = {"VERIFIED": "✅", "NOT_IN_MVP": "⚠️", "FAILED": "❌"}.get(d["status"], "?")
            print(f"  {icon} {cmd}: {d['status']}")
    finally:
        api_proc.terminate()
        api_proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
