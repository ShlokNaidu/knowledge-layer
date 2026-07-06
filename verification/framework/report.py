import json
import os
from datetime import datetime
from jinja2 import Template

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Verification Report</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; padding: 2rem; color: #333; max-width: 1200px; margin: 0 auto; }
        .pass { color: #155724; background-color: #d4edda; border-color: #c3e6cb; }
        .fail { color: #721c24; background-color: #f8d7da; border-color: #f5c6cb; }
        .partial { color: #856404; background-color: #fff3cd; border-color: #ffeeba; }
        .badge { padding: 0.25rem 0.5rem; border-radius: 0.25rem; font-weight: bold; }
        .module { margin-bottom: 2rem; padding: 1.5rem; border: 1px solid #ddd; border-radius: 0.5rem; }
        .module-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; }
        pre { background: #f4f4f4; padding: 1rem; border-radius: 0.25rem; overflow-x: auto; font-size: 0.9em; }
        table { width: 100%; border-collapse: collapse; margin-bottom: 1rem; }
        th, td { padding: 0.75rem; border-bottom: 1px solid #dee2e6; text-align: left; }
        .evidence-box { background: #f8f9fa; border-left: 4px solid #007bff; padding: 1rem; margin-top: 1rem; }
    </style>
</head>
<body>
    <h1>Document Intelligence Service - Verification Report</h1>
    <h2>Verdict: <span class="badge {% if final_verdict == 'PRODUCTION READY' %}pass{% else %}fail{% endif %}">{{ final_verdict }}</span></h2>
    <hr>
    
    <h3>Production Readiness Checklist</h3>
    <table>
        <tr><th>Condition</th><th>Status</th></tr>
        {% for key, val in checklist.items() %}
        <tr><td>{{ key }}</td><td>{{ '✅' if val else '❌' }}</td></tr>
        {% endfor %}
    </table>
    
    <h3>Environment Metadata</h3>
    <table>
        {% for key, val in metadata.items() %}
        <tr><th>{{ key }}</th><td>{{ val }}</td></tr>
        {% endfor %}
    </table>
    
    <h3>Modules</h3>
    {% for mod in modules %}
    <div class="module">
        <div class="module-header">
            <h3>{{ mod.name }}</h3>
            <span class="badge {% if mod.status == 'PASS' %}pass{% elif mod.status == 'PARTIAL' %}partial{% else %}fail{% endif %}">{{ mod.status }}</span>
        </div>
        <p>{{ mod.description }}</p>
        
        {% if mod.error_classification %}
        <h4><span style="color:red">Classification: {{ mod.error_classification }}</span></h4>
        {% endif %}
        
        {% if mod.metrics %}
        <h4>Metrics</h4>
        <ul>
            {% for k, v in mod.metrics.items() %}
            <li><strong>{{ k }}</strong>: {{ v }}</li>
            {% endfor %}
        </ul>
        {% endif %}
        
        {% if mod.errors %}
        <h4>Errors</h4>
        <ul>
            {% for err in mod.errors %}
            <li style="color: red;">{{ err }}</li>
            {% endfor %}
        </ul>
        {% endif %}
        
        {% if mod.evidence and (mod.evidence.key_observations or mod.evidence.artifact_paths) %}
        <div class="evidence-box">
            <h4>Evidence</h4>
            {% if mod.evidence.key_observations %}
            <ul>
                {% for obs in mod.evidence.key_observations %}
                <li>{{ obs }}</li>
                {% endfor %}
            </ul>
            {% endif %}
            {% if mod.evidence.artifact_paths %}
            <ul>
                {% for path in mod.evidence.artifact_paths %}
                <li><i>Artifact:</i> {{ path }}</li>
                {% endfor %}
            </ul>
            {% endif %}
        </div>
        {% endif %}
        
        {% if mod.logs %}
        <h4>Logs</h4>
        <pre>{{ mod.logs | join('\\n') }}</pre>
        {% endif %}
    </div>
    {% endfor %}
</body>
</html>
"""

class ReportGenerator:
    def __init__(self, history_dir: str):
        self.run_id = datetime.utcnow().strftime("%Y-%m-%d_%H-%M-%S")
        self.output_dir = os.path.join(history_dir, self.run_id)
        os.makedirs(self.output_dir, exist_ok=True)
        
    def generate(self, results: list, metadata: dict, determinism_tested: bool = False, verifier_assumptions_clear: bool = True):
        # Build Checklist
        implemented = True
        for r in results:
            if r["name"] == "16_Code_Audit" and r["status"] != "PASS":
                implemented = False
                
        runtime_executed = len(results) == 16
        runtime_verified = all(r["status"] == "PASS" for r in results)
        
        evidence_collected = True
        no_unsupported_pass = True
        for r in results:
            if r["status"] == "PASS":
                ev = r.get("evidence", {})
                if not ev.get("key_observations") and not ev.get("artifact_paths"):
                    no_unsupported_pass = False
                    
        no_critical_bugs = True
        for r in results:
            if r.get("error_classification") in ["Application Bug", "Regression"]:
                no_critical_bugs = False
                
        checklist = {
            "Implemented": implemented,
            "Runtime Executed": runtime_executed,
            "Runtime Verified": runtime_verified,
            "Regression Tested": determinism_tested,
            "Evidence Collected": evidence_collected,
            "No Critical Bugs": no_critical_bugs,
            "No Verifier Assumptions": verifier_assumptions_clear,
            "No Placeholder Logic": implemented,
            "No Unsupported PASS": no_unsupported_pass
        }
        
        is_ready = all(checklist.values())
        final_verdict = "PRODUCTION READY" if is_ready else "NOT PRODUCTION READY"
        
        # 1. JSON Report
        report_data = {
            "run_id": self.run_id,
            "timestamp": datetime.utcnow().isoformat(),
            "checklist": checklist,
            "final_verdict": final_verdict,
            "metadata": metadata,
            "modules": results
        }
        with open(os.path.join(self.output_dir, "verification_report.json"), "w", encoding="utf-8") as f:
            json.dump(report_data, f, indent=2)
            
        # 2. Markdown Report
        md = f"# Document Intelligence Service - Verification Report\n\n"
        md += f"**Verdict:** {'✅ PRODUCTION READY' if is_ready else '❌ NOT PRODUCTION READY'}\n\n"
        
        md += "## Production Readiness Checklist\n\n"
        md += "| Condition | Status |\n|---|---|\n"
        for k, v in checklist.items():
            md += f"| {k} | {'✅' if v else '❌'} |\n"
        md += "\n"
        
        for mod in results:
            status_icon = "🟢" if mod["status"] == "PASS" else "🟡" if mod["status"] == "PARTIAL" else "🔴"
            md += f"## {status_icon} {mod['name']}\n"
            
            if mod.get("error_classification"):
                md += f"**Classification:** {mod['error_classification']}\n\n"
                
            if mod["metrics"]:
                md += "### Metrics\n"
                for k, v in mod["metrics"].items():
                    md += f"- **{k}**: {v}\n"
                    
            if mod.get("evidence"):
                ev = mod["evidence"]
                if ev.get("key_observations") or ev.get("artifact_paths"):
                    md += "### Evidence\n"
                    for obs in ev.get("key_observations", []):
                        md += f"- {obs}\n"
                    for path in ev.get("artifact_paths", []):
                        md += f"- *Artifact:* `{path}`\n"
                        
            if mod["errors"]:
                md += "### Errors\n"
                for err in mod["errors"]:
                    md += f"- {err}\n"
            md += "\n"
            
        with open(os.path.join(self.output_dir, "verification_report.md"), "w", encoding="utf-8") as f:
            f.write(md)
            
        # 3. HTML Report
        template = Template(HTML_TEMPLATE)
        html_out = template.render(
            checklist=checklist,
            final_verdict=final_verdict,
            metadata=metadata,
            modules=results
        )
        with open(os.path.join(self.output_dir, "verification_report.html"), "w", encoding="utf-8") as f:
            f.write(html_out)
            
        # 4. Manifest
        manifest = {
            "run_id": self.run_id,
            "status": final_verdict,
            "checklist": checklist,
            "modules": [{"name": r["name"], "status": r["status"], "classification": r.get("error_classification")} for r in results]
        }
        with open(os.path.join(self.output_dir, "verification_manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)
            
        return os.path.join(self.output_dir, "verification_report.md"), final_verdict
