from fastapi import APIRouter, HTTPException
from typing import Dict, Any

router = APIRouter()

# Global in-memory dictionary for tracking background task progress
# Format: { task_id: {"status": "Processing...", "progress": 10, "result": None, "error": None} }
task_tracker: Dict[str, Dict[str, Any]] = {}

@router.get("/progress/{task_id}")
async def get_progress(task_id: str):
    if task_id not in task_tracker:
        raise HTTPException(status_code=404, detail="Task not found")
    return task_tracker[task_id]
