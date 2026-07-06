import asyncio
import argparse
import yaml
import sys
import os
import importlib
from pathlib import Path

# Ensure the root project directory is in the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from verification.framework.environment import get_system_metadata
from verification.framework.dataset_protector import GoldenDatasetProtector
from verification.framework.bug_bundler import BugBundler
from verification.framework.report import ReportGenerator
from verification.framework.timing import timing_framework
from verification.framework.artifact_verifier import ArtifactVerifier

def load_config(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)
        
def discover_modules(modules_dir: Path):
    mods = []
    sys.path.insert(0, str(modules_dir.parent.parent)) # ensure root is in path
    for file in sorted(modules_dir.glob("*.py")):
        if file.name.startswith("__"): continue
        module_name = f"verification.modules.{file.stem}"
        mod = importlib.import_module(module_name)
        
        # Find the class that inherits from VerificationModule
        for attr_name in dir(mod):
            attr = getattr(mod, attr_name)
            if isinstance(attr, type) and attr.__module__ == module_name:
                from verification.framework.base_module import VerificationModule
                if issubclass(attr, VerificationModule) and attr is not VerificationModule:
                    mods.append(attr())
    return mods

def check_verifier_assumptions() -> bool:
    """Checks production code for known verifier assumptions."""
    main_py_path = Path("knowledge_service/api/main.py")
    if not main_py_path.exists():
        return True
    with open(main_py_path, "r", encoding="utf-8") as f:
        content = f.read()
        if "<!-- DEVELOPER MODE -->" in content:
            return False
    return True

async def main():
    parser = argparse.ArgumentParser(description="Document Intelligence Service - Verification Harness")
    parser.add_argument("--mode", choices=["smoke", "regression", "full"], default="regression")
    parser.add_argument("--reset-db", action="store_true", help="Wipes the database before running.")
    parser.add_argument("--replay", type=str, help="Replay a specific failure bundle.")
    parser.add_argument("--compare", nargs=2, help="Compare two historical runs.")
    parser.add_argument("--modules", nargs="+", metavar="MODULE_PREFIX",
                        help="Run only specific modules by prefix, e.g. --modules 07 10 14")
    parser.add_argument("--determinism-check", action="store_true", help="Run modules twice to verify determinism")
    
    args = parser.parse_args()
    
    if args.replay:
        print(f"Replay mode not fully implemented. Would replay: {args.replay}")
        return 0
        
    if args.compare:
        print(f"Compare mode not fully implemented. Would compare {args.compare[0]} and {args.compare[1]}")
        return 0
        
    config = load_config("verification/config.yaml")
    
    if args.reset_db:
        print("Resetting database...")
        ret = os.system("docker compose down -v && docker compose up -d")
        if ret != 0:
            print("Failed to reset database via docker compose!")
            return 2
        import time
        print("Waiting 5s for DB to boot...")
        time.sleep(5)
        ret = os.system("uv run alembic upgrade head")
        if ret != 0:
            print("Failed to run alembic upgrade head!")
            return 2
        
    print("Validating Golden Dataset Integrity...")
    protector = GoldenDatasetProtector(config["paths"]["golden_dataset"])
    try:
        protector.validate()
    except ValueError as e:
        print(f"Dataset validation failed: {e}")
        return 2
    
    module_filter = getattr(args, 'modules', None)
    filter_label = f" [filtering: {', '.join(module_filter)}]" if module_filter else ""
    print(f"Discovering Verification Modules... (Mode: {args.mode}){filter_label}")
    all_modules = discover_modules(Path("verification/modules"))
    if module_filter:
        modules = [m for m in all_modules if any(m.name.startswith(p) for p in module_filter)]
        if not modules:
            print(f"No modules matched prefixes: {module_filter}")
            return 1
    else:
        modules = all_modules
    
    results = []
    metadata = get_system_metadata()
    metadata["verification_mode"] = args.mode
    
    any_critical_failures = False
    
    for mod in modules:
        print(f"\\n[{mod.name}] {mod.description}")
        with timing_framework.measure("global", f"execute_{mod.name}"):
            try:
                res = await mod.execute(config, mode=args.mode, determinism_check=args.determinism_check)
            except Exception as e:
                import traceback
                print(f"Module {mod.name} crashed: {e}")
                traceback.print_exc()
                res = {
                    "status": "FAIL",
                    "metrics": {},
                    "logs": [],
                    "errors": [f"Unhandled exception: {str(e)}"],
                    "artifacts": {},
                    "evidence": {"key_observations": [], "artifact_paths": []},
                    "error_classification": "Verification Failure"
                }
            
        res["name"] = mod.name
        res["description"] = mod.description
        results.append(res)
        
        if res["status"] == "FAIL":
            print(f"  -> FAIL: {res['errors']}")
            any_critical_failures = True
        else:
            print(f"  -> {res['status']}")
            
    print("\\nChecking Verifier Assumptions...")
    assumptions_clear = check_verifier_assumptions()
    if not assumptions_clear:
        print("  -> FAIL: Found verifier assumptions in production code (main.py).")
    else:
        print("  -> PASS: No verifier assumptions found.")
            
    print("\\nGenerating Reports...")
    reporter = ReportGenerator(config["paths"]["history"])
    report_path, final_verdict = reporter.generate(
        results, 
        metadata, 
        determinism_tested=args.determinism_check, 
        verifier_assumptions_clear=assumptions_clear
    )
    
    # Verify artifacts
    verifier = ArtifactVerifier()
    report_dir = os.path.dirname(report_path)
    for rep in ["verification_report.json", "verification_report.md", "verification_report.html", "verification_manifest.json"]:
        v = verifier.verify(os.path.join(report_dir, rep))
        if not v["exists"] or not v["non_empty"]:
            print(f"Warning: Artifact {rep} failed integrity check.")
            
    # Check module artifacts
    for r in results:
        for p in r.get("evidence", {}).get("artifact_paths", []):
            v = verifier.verify(p)
            if not v["exists"]:
                print(f"Warning: Module {r['name']} claimed artifact {p} but it does not exist.")
    
    print(f"\\nFinal Verdict: {final_verdict}")
    print(f"Report saved to: {report_path}")
    
    if final_verdict != "PRODUCTION READY":
        print("Generating Bug Bundle...")
        bundler = BugBundler(config["paths"]["artifacts"])
        bundle_path = bundler.create_bundle()
        print(f"Bug Bundle created at: {bundle_path}")
        return 2
        
    return 0

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
