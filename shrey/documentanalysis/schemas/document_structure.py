from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

# ─── PHASE 1: Parse Layer Models (Zero Intelligence) ──────────

class DocImage(BaseModel):
    bbox: tuple[float, float, float, float]
    page: int
    resolution: Optional[Dict[str, Any]] = None

class DocTable(BaseModel):
    table_id: str
    page: int
    bbox: tuple[float, float, float, float]
    raw_csv: str
    cells: List[List[str]] = Field(default_factory=list)

class DocWord(BaseModel):
    word_id: str
    text: str
    bbox: tuple[float, float, float, float]
    confidence: float

class DocLine(BaseModel):
    line_id: str
    text: str
    bbox: tuple[float, float, float, float]
    words: List[DocWord] = Field(default_factory=list)

class DocBlock(BaseModel):
    block_id: str
    page: int
    bbox: tuple[float, float, float, float]
    text: str
    font_size_max: float
    is_bold: bool
    lines: List[DocLine] = Field(default_factory=list)
    archetype: str = "PROSE_NARRATIVE"

class DocPage(BaseModel):
    page_number: int
    blocks: List[DocBlock] = Field(default_factory=list)
    tables: List[DocTable] = Field(default_factory=list)
    images: List[DocImage] = Field(default_factory=list)
    uncertainty_flags: Dict[str, Any] = Field(default_factory=dict)

class RawDocument(BaseModel):
    """The absolute physical truth of the document."""
    doc_id: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    pages: List[DocPage] = Field(default_factory=list)

# ─── V7 STRUCTURE GRAPH MODELS ─────────────────────────────────

class DocumentSection(BaseModel):
    """A logical section of the document bounded by headers."""
    section_id: str
    title: str
    level: int  # 1 for H1, 2 for H2
    start_page: int
    end_page: int
    text_content: str
    table_ids: List[str] = Field(default_factory=list)

class DocumentStructureGraph(BaseModel):
    """The deterministic structural map of the document."""
    raw_document: RawDocument
    sections: List[DocumentSection] = Field(default_factory=list)
    toc_entries: List[Dict[str, Any]] = Field(default_factory=list)
    uncertainty_flags: Dict[str, Any] = Field(default_factory=dict)
