import zipfile
import os
from pathlib import Path
from datetime import datetime

class BugBundler:
    def __init__(self, artifacts_dir: str):
        self.artifacts_dir = Path(artifacts_dir)
        
    def create_bundle(self, run_id: str = None) -> str:
        """Zips up the entire artifacts directory and saves it."""
        if not run_id:
            run_id = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            
        zip_path = self.artifacts_dir.parent / f"bug_report_{run_id}.zip"
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, _, files in os.walk(self.artifacts_dir):
                for file in files:
                    file_path = Path(root) / file
                    rel_path = file_path.relative_to(self.artifacts_dir)
                    zipf.write(file_path, arcname=str(rel_path))
                    
        return str(zip_path)
