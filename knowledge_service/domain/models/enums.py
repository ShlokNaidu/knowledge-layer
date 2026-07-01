from enum import Enum

class AgentType(str, Enum):
    RESEARCH = 'RESEARCH'
    CODE = 'CODE'
    DOCUMENT_ANALYSIS = 'DOCUMENT_ANALYSIS'
    DOCUMENT_GENERATOR = 'DOCUMENT_GENERATOR'
    VISUALIZATION = 'VISUALIZATION'
    UNKNOWN = 'UNKNOWN'

class DocumentType(str, Enum):
    REPORT = 'REPORT'
    CODE = 'CODE'
    OCR = 'OCR'
    TABLE = 'TABLE'
    MARKDOWN = 'MARKDOWN'
    CHAT = 'CHAT'
    PDF = 'PDF'
    DOCX = 'DOCX'
    JSON = 'JSON'
    OTHER = 'OTHER'

class ChunkingStrategy(str, Enum):
    RECURSIVE = 'RECURSIVE'
    MARKDOWN = 'MARKDOWN'
    CODE = 'CODE'
    TABLE = 'TABLE'
    CUSTOM = 'CUSTOM'

class RetrievalStrategy(str, Enum):
    DENSE = 'DENSE'
    SPARSE = 'SPARSE'
    HYBRID = 'HYBRID'

class RelationshipType(str, Enum):
    GENERATED_FROM = 'GENERATED_FROM'
    REFERENCES = 'REFERENCES'
    DERIVED_FROM = 'DERIVED_FROM'
    ANALYZES = 'ANALYZES'
    VISUALIZES = 'VISUALIZES'
    SUMMARIZES = 'SUMMARIZES'
    RELATED_TO = 'RELATED_TO'
