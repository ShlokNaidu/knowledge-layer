import hashlib
import os
import json
from pathlib import Path
from typing import Dict, Any

class GoldenDatasetProtector:
    def __init__(self, dataset_path: str):
        self.dataset_path = Path(dataset_path)
        self.manifest_file = self.dataset_path / "manifest.json"
        self.checksum_file = self.dataset_path / "checksums.json"
        # backward compatibility
        self.legacy_hash_file = self.dataset_path.parent / "dataset_hashes.json"
        
    def _compute_hash(self, file_path: Path) -> str:
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
        
    def generate_hashes(self) -> Dict[str, str]:
        hashes = {}
        if not self.dataset_path.exists():
            return hashes
            
        for root, _, files in os.walk(self.dataset_path):
            for file in files:
                if file.endswith(".json") or file.endswith(".txt") or file.endswith(".md"):
                    if file in ["manifest.json", "checksums.json"]:
                        continue # Exclude these from recursive file hashing
                    file_path = Path(root) / file
                    rel_path = file_path.relative_to(self.dataset_path).as_posix()
                    hashes[rel_path] = self._compute_hash(file_path)
        return hashes
        
    def validate(self) -> bool:
        """Validates current dataset against frozen hashes in manifest.json. Raises Exception if tampered."""
        # Check manifest checksum first
        if not self.checksum_file.exists():
            raise ValueError("Golden Dataset missing checksums.json. Configuration Error.")
            
        if not self.manifest_file.exists():
            raise ValueError("Golden Dataset missing manifest.json. Configuration Error.")
            
        with open(self.checksum_file, "r", encoding="utf-8") as f:
            checksums = json.load(f)
            
        actual_manifest_hash = self._compute_hash(self.manifest_file)
        expected_manifest_hash = checksums.get("manifest.json")
        
        if actual_manifest_hash != expected_manifest_hash:
            raise ValueError("Golden Dataset manifest.json tampered! Checksum mismatch. Configuration Error.")
            
        with open(self.manifest_file, "r", encoding="utf-8") as f:
            manifest = json.load(f)
            
        frozen_hashes = manifest.get("file_checksums", {})
        current_hashes = self.generate_hashes()
        
        if set(frozen_hashes.keys()) != set(current_hashes.keys()):
            missing = set(frozen_hashes.keys()) - set(current_hashes.keys())
            added = set(current_hashes.keys()) - set(frozen_hashes.keys())
            raise ValueError(f"Golden Dataset modified! Missing files: {missing}, Added files: {added}. Configuration Error.")
            
        for path, old_hash in frozen_hashes.items():
            if current_hashes[path] != old_hash:
                raise ValueError(f"Golden Dataset tampered! File {path} has a mismatched hash. Configuration Error.")
                
        # Optional: Validate doc count
        if manifest.get("document_count") is not None:
            doc_count = sum(1 for p in current_hashes.keys() if "documents/" in p)
            if doc_count != manifest["document_count"]:
                raise ValueError(f"Golden Dataset document count mismatch! Expected {manifest['document_count']}, got {doc_count}. Configuration Error.")
                
        return True

    def regenerate(self):
        """Regenerates the manifest.json and checksums.json from the current dataset state."""
        import datetime
        current_hashes = self.generate_hashes()
        
        doc_count = sum(1 for p in current_hashes.keys() if "documents/" in p)
        
        manifest = {
            "dataset_version": "1.0",
            "created_at": datetime.datetime.utcnow().isoformat() + "Z",
            "document_count": doc_count,
            "expected_chunk_count": doc_count,  # simplified
            "expected_embedding_count": doc_count,
            "file_checksums": current_hashes
        }
        
        with open(self.manifest_file, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)
            
        manifest_hash = self._compute_hash(self.manifest_file)
        
        checksums = {
            "manifest.json": manifest_hash
        }
        
        with open(self.checksum_file, "w", encoding="utf-8") as f:
            json.dump(checksums, f, indent=2)
            
        print("Successfully regenerated golden dataset manifest and checksums.")

