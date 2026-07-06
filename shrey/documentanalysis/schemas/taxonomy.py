"""
Inscriptor Document Taxonomy Schema
Defines the domains, types, and extraction strategies for documents.
"""

from typing import Literal
from pydantic import BaseModel

DomainLevel = Literal["Financial", "Legal", "Regulatory", "Transactional", "Research", "Technical", "HR", "Unknown"]

# Level 2 Document Types
DocTypeLevel = Literal[
    "sec_filing",
    "annual_report",
    "earnings_report",
    "contract",
    "invoice",
    "purchase_order",
    "bank_statement",
    "receipt",
    "policy",
    "whitepaper",
    "market_research",
    "compliance_document",
    "business_report",
    "strategy_document",
    "resume",
    "technical_doc",
    "meeting_notes",
    "knowledge_doc",
    "legislation",
    "legal",
    "unknown"
]

# Level 3 Extraction Strategy
ExtractionStrategy = Literal[
    "DenseNumerical",
    "ClauseExtraction",
    "FormExtraction",
    "NarrativeSynthesis",
    "MultiModalExtraction"
]

class DocumentClassification(BaseModel):
    """Represents the classification metadata for an analyzed document."""
    domain: DomainLevel
    document_type: DocTypeLevel
    strategy: ExtractionStrategy
    confidence: float
