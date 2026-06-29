class KnowledgeServiceError(Exception):
    """Base exception for Knowledge Service"""
    pass

class DocumentNotFoundError(KnowledgeServiceError):
    pass

class InvalidMetadataError(KnowledgeServiceError):
    pass

class ChunkingError(KnowledgeServiceError):
    pass

class EmbeddingGenerationError(KnowledgeServiceError):
    pass

class VectorStoreError(KnowledgeServiceError):
    pass
