from pydantic import BaseModel, ConfigDict
from typing import Any

class OCRResult(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)
    text: str
    confidence: float
    provider: str
    page_count: int
    raw_result: Any = None

class OCRException(Exception):
    """Exception raised for errors in the OCR pipeline."""
    def __init__(self, message: str, provider: str = "unknown"):
        self.provider = provider
        super().__init__(f"[OCR Failure - {provider}] {message}")
