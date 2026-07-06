import os
from pathlib import Path
from typing import Dict, Any

class ArtifactVerifier:
    def verify(self, path: str) -> Dict[str, Any]:
        """Verify the integrity of a generated artifact."""
        file_path = Path(path)
        exists = file_path.exists()
        size_bytes = 0
        readable = False
        non_empty = False
        
        if exists:
            size_bytes = file_path.stat().st_size
            non_empty = size_bytes > 0
            try:
                with open(file_path, "rb") as f:
                    f.read(1)
                readable = True
            except IOError:
                readable = False
                
        return {
            "path": path,
            "exists": exists,
            "size_bytes": size_bytes,
            "readable": readable,
            "non_empty": non_empty
        }
