from typing import Dict, Any, List
from pydantic import BaseModel

class InterpretedTable(BaseModel):
    table_id: str
    page: int
    table_type: str # e.g., "Financial", "RiskMatrix", "Generic"
    structured_data: List[Dict[str, Any]]
