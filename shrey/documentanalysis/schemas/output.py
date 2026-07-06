"""
Inscriptor — Output Schemas

Pydantic models for document analysis results, anomalies,
internal tool outputs, and self-evaluation.
"""

from __future__ import annotations

from typing import Literal, Generic, TypeVar, Any

from pydantic import BaseModel, Field

T = TypeVar("T")

class Evidence(BaseModel, Generic[T]):
    """Generic wrapper for extracted values including confidence and provenance."""
    value: T
    confidence: float = 1.0
    provenance_bbox: tuple[float, float, float, float] | None = None
    source_engine: Literal["parser", "ocr", "regex", "ner", "llm", "hybrid", "rules"] = "hybrid"
    alternative_values: list[T] = Field(default_factory=list)

class MasterContentSchema(BaseModel):
    """The unified structure for all extracted document intelligence."""
    kg_branch: dict = Field(default_factory=dict)
    chunk_branch: dict = Field(default_factory=dict)
    summary_branch: dict = Field(default_factory=dict)
    deterministic_branch: dict = Field(default_factory=dict)
    pipeline_meta: dict = Field(default_factory=dict)

class Anomaly(BaseModel):
    """A single anomaly / issue detected in the document."""

    field: str = Field(..., description="Which field has the issue.")
    severity: Literal["info", "warning", "critical"] = Field(
        ..., description="Severity level of the anomaly."
    )
    anomaly_source: Literal["extraction_error", "document_error", "validation_error"] = Field(
        default="validation_error", description="The origin of the anomaly."
    )
    description: str = Field(..., description="Human-readable explanation.")
    expected: str | None = Field(
        default=None, description="What the correct value should be."
    )
    found: str | None = Field(
        default=None, description="What was actually in the document."
    )


from pydantic import computed_field

class DocumentAnalysisResult(BaseModel):
    """V5 Final structured output returned by the agent."""

    document_category: str = Field(..., description="Broad document category (e.g. Transactional, Research).")
    document_type: str = Field(..., description="Specific detected document type (e.g. invoice, whitepaper).")
    extraction_strategy: str = Field(..., description="Strategy used for extraction (e.g. FormExtraction, NarrativeSynthesis).")
    metadata: dict = Field(default_factory=dict, description="Metadata.")
    completeness: dict = Field(default_factory=dict, description="Completeness scores.")
    confidence: dict = Field(default_factory=dict, description="Confidence metrics.")
    low_confidence_sections: list[str] = Field(default_factory=list, description="Failed contracts.")
    structured_data: dict = Field(default_factory=dict, description="Orthogonal extraction output.")
    document_summary: str | None = Field(default=None, description="A knowledge-dense AI-generated summary of the document (1-10 lines, scaled by complexity).")
    processing_steps: list[str] = Field(default_factory=list, description="Timeline of execution steps for the frontend.")
    metrics: dict = Field(default_factory=dict, description="Processing time and token usage metrics.")
    mcs: MasterContentSchema = Field(default_factory=MasterContentSchema, description="Master Context State.")
    rag_payload: list = Field(default_factory=list, exclude=True, description="Internal payload for vector DB.")
    
    @computed_field
    @property
    def discovered_insights(self) -> list[str]:
        return self.mcs.summary_branch.get("key_highlights", []) if getattr(self.mcs, 'summary_branch', None) else []
        
    @computed_field
    @property
    def entity_memory(self) -> list[str]:
        return self.mcs.summary_branch.get("main_entities", []) if getattr(self.mcs, 'summary_branch', None) else []
        
    @computed_field
    @property
    def conflicts(self) -> list[dict]:
        return self.mcs.pipeline_meta.get("anomalies", []) if getattr(self.mcs, 'pipeline_meta', None) else []
        
    @computed_field
    @property
    def raw_tables(self) -> list[dict]:
        return []
        
    @computed_field
    @property
    def anomalies(self) -> list[dict]:
        return self.mcs.pipeline_meta.get("anomalies", []) if getattr(self.mcs, 'pipeline_meta', None) else []

