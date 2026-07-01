from typing import List, Dict, Any
from abc import ABC, abstractmethod
from uuid import UUID

class BaseChunker(ABC):
    """
    Base interface for all chunking strategies.
    """
    
    @abstractmethod
    def chunk(self, text: str, document_id: UUID, metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Splits the text into smaller chunks.
        Returns a list of dictionaries that represent the raw chunk data (text, index, metadata).
        These will be mapped to the strongly-typed Chunk model by the ingestion service.
        """
        pass
