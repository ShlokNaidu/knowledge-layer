from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class StageMetrics(BaseModel):
    latency_ms: float = 0.0
    tokens_processed: Optional[int] = None
    chunks_processed: Optional[int] = None
    status: str = "SUCCESS"
    error: Optional[str] = None

class AnalysisTrace(BaseModel):
    document_structure_probabilities: Dict[str, float] = Field(default_factory=dict)
    code_percentage: float = 0.0
    table_percentage: float = 0.0
    heading_hierarchy_depth: int = 0
    average_sentence_length: float = 0.0
    average_paragraph_length: float = 0.0
    estimated_semantic_cohesion: float = 0.0
    estimated_structural_complexity: float = 0.0
    estimated_redundancy: float = 0.0
    estimated_information_density: float = 0.0
    document_size_bytes: int = 0
    document_entropy: float = 0.0
    query_characteristics: Optional[Dict[str, Any]] = None
    metrics: StageMetrics = Field(default_factory=StageMetrics)

class DecisionTrace(BaseModel):
    chunking_pipeline: List[str] = Field(default_factory=list)
    retrieval_pipeline: List[str] = Field(default_factory=list)
    compression_strategy: str = "NONE"
    top_k: int = 10
    thresholds_applied: Dict[str, float] = Field(default_factory=dict)
    reasoning: List[str] = Field(default_factory=list)
    confidence: float = 1.0
    metrics: StageMetrics = Field(default_factory=StageMetrics)

class ChunkingTrace(BaseModel):
    strategies_executed: List[str] = Field(default_factory=list)
    chunks_created: int = 0
    metrics: StageMetrics = Field(default_factory=StageMetrics)

class EmbeddingTrace(BaseModel):
    batch_count: int = 0
    embeddings_generated: int = 0
    duplicates_detected: int = 0
    cache_hits: int = 0
    metrics: StageMetrics = Field(default_factory=StageMetrics)

class RetrievalTrace(BaseModel):
    stages_executed: List[str] = Field(default_factory=list)
    candidates_found: int = 0
    final_results: int = 0
    metrics: StageMetrics = Field(default_factory=StageMetrics)

class CompressionTrace(BaseModel):
    original_tokens: int = 0
    compressed_tokens: int = 0
    citations_preserved: int = 0
    metrics: StageMetrics = Field(default_factory=StageMetrics)

class ExplainabilityReport(BaseModel):
    request_id: str
    analysis: Optional[AnalysisTrace] = None
    decision: Optional[DecisionTrace] = None
    chunking: Optional[ChunkingTrace] = None
    embedding: Optional[EmbeddingTrace] = None
    retrieval: Optional[RetrievalTrace] = None
    compression: Optional[CompressionTrace] = None
