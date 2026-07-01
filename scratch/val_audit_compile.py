import json
import os
from pathlib import Path

def audit_repository():
    target_dir = Path("knowledge_service")
    audit_results = {
        "TODO": [],
        "FIXME": [],
        "pass": [],
        "NotImplementedError": [],
        "assert True": [],
        "Mock": []
    }
    
    for fpath in target_dir.rglob("*.py"):
        content = fpath.read_text(encoding="utf-8")
        lines = content.splitlines()
        for i, line in enumerate(lines):
            line_str = line.strip()
            # Simple matching
            if "TODO" in line_str: audit_results["TODO"].append(f"{fpath}:{i+1}")
            if "FIXME" in line_str: audit_results["FIXME"].append(f"{fpath}:{i+1}")
            if line_str == "pass": audit_results["pass"].append(f"{fpath}:{i+1}")
            if "raise NotImplementedError" in line_str: audit_results["NotImplementedError"].append(f"{fpath}:{i+1}")
            if "assert True" in line_str: audit_results["assert True"].append(f"{fpath}:{i+1}")
            if "Mock" in line_str: audit_results["Mock"].append(f"{fpath}:{i+1}")
            
    return audit_results

def generate_reports():
    # Load all JSONs
    try: env_res = json.loads(Path("scratch/val_env_results.json").read_text())
    except: env_res = {}
    
    try: ingest_res = json.loads(Path("scratch/val_ingest_results.json").read_text())
    except: ingest_res = {}
    
    try: ret_res = json.loads(Path("scratch/val_retrieval_results.json").read_text())
    except: ret_res = {}
    
    try: api_res = json.loads(Path("scratch/val_api_cli_results.json").read_text())
    except: api_res = {}
    
    try: stress_res = json.loads(Path("scratch/val_stress_results.json").read_text())
    except: stress_res = {}
    
    audit_res = audit_repository()
    
    # Generate Performance Report
    perf_md = f"""# Performance Characterization Report
## Embedding Generation
- Load Time (Cold): {env_res.get('lifecycle_cold', {}).get('embedding_load_time_s')} s
## Reranker Model
- Load Time (Cold): {env_res.get('lifecycle_cold', {}).get('reranker_load_time_s')} s
## Latency Profile
- Average Cold Retrieval (ms): {ret_res.get('global_metrics', {}).get('avg_cold_latency', 0):.2f}
- Average Warm Retrieval (ms): {ret_res.get('global_metrics', {}).get('avg_warm_latency', 0):.2f}
"""
    Path("test_results/fake_orch_test/performance_report.md").write_text(perf_md)
    
    # Generate Retrieval Quality Report
    qual_md = f"""# Retrieval Quality Report
## Global Metrics
- MRR: {ret_res.get('global_metrics', {}).get('mrr', 0):.4f}
- Recall@1: {ret_res.get('global_metrics', {}).get('recall_at_1', 0):.4f}
- Recall@3: {ret_res.get('global_metrics', {}).get('recall_at_3', 0):.4f}
- Recall@5: {ret_res.get('global_metrics', {}).get('recall_at_5', 0):.4f}
- Recall@10: {ret_res.get('global_metrics', {}).get('recall_at_10', 0):.4f}
- Consistency Pass Rate: {ret_res.get('global_metrics', {}).get('consistency_pass_rate', 0) * 100}%
"""
    Path("test_results/fake_orch_test/retrieval_quality.md").write_text(qual_md)
    
    # Generate Stress Test Report
    stress_md = f"""# Stress Test Report
"""
    for r in stress_res.get("stress_test", []):
        stress_md += f"## Concurrency {r['concurrency']}\n"
        stress_md += f"- Throughput: {r['throughput_req_per_s']} req/s\n"
        stress_md += f"- Errors: {r['errors']}\n"
    Path("test_results/fake_orch_test/stress_test.md").write_text(stress_md)
    
    # Generate Memory Profile
    mem_md = f"""# Memory Profile Report
## Model Lifecycle
- Memory before load: {env_res.get('lifecycle_cold', {}).get('memory_before_load_mb')} MB
- Memory after embedding: {env_res.get('lifecycle_cold', {}).get('memory_after_embedding_mb')} MB
- Memory after reranker: {env_res.get('lifecycle_cold', {}).get('memory_after_reranker_mb')} MB
- Peak Memory: {env_res.get('lifecycle_cold', {}).get('peak_memory_mb')} MB

## Long Running Stability (500 requests)
"""
    for r in stress_res.get("stability_test", []):
        mem_md += f"- Req {r['request_num']}: Mem={r['memory_mb']} MB, Latency={r['latency_s']} s\n"
    Path("test_results/fake_orch_test/memory_profile.md").write_text(mem_md)
    
    # Generate API Validation
    api_md = f"""# API Validation Report
"""
    for endpoint, data in api_res.get("api_validation", {}).items():
        api_md += f"## {endpoint}\n- Status: {data['status']}\n"
    Path("test_results/fake_orch_test/api_validation.md").write_text(api_md)

    # Generate CLI Validation
    cli_md = f"""# CLI Validation Report
"""
    for cmd, data in api_res.get("cli_validation", {}).items():
        cli_md += f"## {cmd}\n- Status: {data['status']}\n- Exit Code: {data['exit_code']}\n"
    Path("test_results/fake_orch_test/cli_validation.md").write_text(cli_md)
    
    # Generate Runtime Validation
    run_md = f"""# Runtime Validation Report
## Ingestion
- Documents: {ingest_res.get('analysis', {}).get('database', {}).get('documents')}
- Chunks: {ingest_res.get('analysis', {}).get('database', {}).get('chunks')}
- Embeddings: {ingest_res.get('analysis', {}).get('database', {}).get('embeddings')}
## Database Vectors
- Dimension: {ingest_res.get('analysis', {}).get('embedding', {}).get('embedding_dimension')}
## Chunking Strategies executed
- {ingest_res.get('analysis', {}).get('chunking', {}).get('executed_chunkers')}
"""
    Path("test_results/fake_orch_test/runtime_validation.md").write_text(run_md)
    
    # Generate Repository Audit
    aud_md = f"""# Repository Audit Report
"""
    for key, items in audit_res.items():
        aud_md += f"## {key} ({len(items)})\n"
        for i in items:
            aud_md += f"- `{i}`\n"
    Path("test_results/fake_orch_test/repository_audit.md").write_text(aud_md)

    print("Generated 8 validation reports in test_results/fake_orch_test/")

if __name__ == "__main__":
    generate_reports()
