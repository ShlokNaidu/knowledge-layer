"""
Inscriptor — Input Schemas

Pydantic models for document analysis requests.
"""

from pydantic import BaseModel, Field


class DocumentAnalysisRequest(BaseModel):
    """Request payload for analyzing a document."""

    file_path: str | None = Field(
        default=None,
        description="Path to the uploaded document file (PDF or image).",
    )
    file_paths: list[str] | None = Field(
        default=None,
        description="List of paths for batch processing or cross-validation.",
    )
    document_type: str | None = Field(
        default=None,
        description=(
            "Optional hint for document type. "
            "Agent auto-detects if not provided. "
            "Values: invoice, purchase_order, contract, resume, bank_statement."
        ),
    )
    explicit_query: str | None = Field(
        default=None,
        description="Optional custom user query or question to guide the analysis summary.",
    )
    analysis_depth: str = Field(
        default="standard",
        description="Analysis depth: 'quick', 'standard', or 'thorough'.",
    )
    check_calculations: bool = Field(
        default=True,
        description="Whether to verify mathematical calculations in the document.",
    )
    check_compliance: bool = Field(
        default=True,
        description="Whether to validate Indian business fields (GSTIN, PAN, etc.).",
    )
    llm_provider: str = Field(
        default="groq",
        description="LLM provider to use. Only 'groq' is currently supported."
    )
    llm_model: str | None = Field(
        default=None,
        description="The specific model to use (falls back to config default if not provided).",
    )
