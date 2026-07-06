import platform
import psutil
import subprocess
import httpx
from typing import Dict, Any

def get_git_info() -> Dict[str, str]:
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL).decode().strip()
        branch = subprocess.check_output(["git", "rev-parse", "--abbrev-ref", "HEAD"], stderr=subprocess.DEVNULL).decode().strip()
        status = subprocess.check_output(["git", "status", "--porcelain"], stderr=subprocess.DEVNULL).decode().strip()
        return {
            "git_commit": commit,
            "git_branch": branch,
            "is_dirty": bool(status)
        }
    except Exception:
        return {
            "git_commit": "unknown",
            "git_branch": "unknown",
            "is_dirty": False
        }

def get_system_metadata() -> Dict[str, Any]:
    meta = get_git_info()
    meta.update({
        "python_version": platform.python_version(),
        "os": platform.system(),
        "os_release": platform.release(),
        "cpu": platform.processor(),
        "ram_gb": round(psutil.virtual_memory().total / (1024**3), 2),
    })
    
    # Try to check GPU
    try:
        nvidia_smi = subprocess.check_output(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], stderr=subprocess.DEVNULL).decode().strip()
        meta["gpu"] = nvidia_smi
        meta["gpu_available"] = True
    except Exception:
        meta["gpu"] = "None"
        meta["gpu_available"] = False
        
    return meta
