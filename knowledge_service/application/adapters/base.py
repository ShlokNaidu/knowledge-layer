from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from uuid import UUID
import uuid

from knowledge_service.domain.models.document import KnowledgeDocument
from knowledge_service.domain.models.enums import AgentType, DocumentType, ChunkingStrategy

class BaseAdapter(ABC):
    """
    Base contract for all agent payload adapters.
    Guarantees that any payload is normalized into a Canonical KnowledgeDocument.
    """

    @abstractmethod
    def adapt(self, payload: Dict[str, Any]) -> KnowledgeDocument:
        """
        Adapts a raw agent payload into a normalized KnowledgeDocument.
        Must handle normalization, metadata extraction, and set the chunking strategy.
        """
        pass

    def _extract_uuid(self, payload: Dict[str, Any], keys: list[str]) -> Optional[UUID]:
        """Helper to extract a UUID from multiple possible keys."""
        for key in keys:
            val = payload.get(key)
            if val:
                try:
                    return UUID(str(val))
                except ValueError:
                    pass
        return None

    def _get_or_generate_knowledge_id(self, payload: Dict[str, Any]) -> UUID:
        """Extracts task_id/execution_id as knowledge_id, or generates one."""
        extracted = self._extract_uuid(payload, ["task_id", "execution_id"])
        return extracted if extracted else uuid.uuid4()
