from typing import Dict, Any
from knowledge_service.application.adapters.base import BaseAdapter
from knowledge_service.domain.models.document import KnowledgeDocument
from knowledge_service.domain.models.enums import AgentType, DocumentType, ChunkingStrategy

class CodeAdapter(BaseAdapter):
    def adapt(self, payload: Dict[str, Any]) -> KnowledgeDocument:
        knowledge_id = self._get_or_generate_knowledge_id(payload)
        
        # Safe extraction of nested data
        data = payload.get("data", {})
        content = data.get("content", {})
        
        code = content.get("code", "")
        explanation = content.get("explanation", "")
        
        # Normalization Rules: Combine code and explanation
        searchable_content = ""
        if explanation:
            searchable_content += f"{explanation}\n\n"
        if code:
            lang = content.get("language", data.get("language", ""))
            searchable_content += f"```{lang}\n{code}\n```"
            
        if not searchable_content:
            searchable_content = payload.get("content", str(payload))
            
        # Metadata Extraction
        metadata = {
            "language": content.get("language", data.get("language")),
            "framework": content.get("framework", data.get("framework")),
            "task_id": payload.get("task_id")
        }
        
        return KnowledgeDocument(
            knowledge_id=knowledge_id,
            source_agent=AgentType.CODE,
            document_type=DocumentType.CODE,
            title=f"Code snippet ({metadata['language'] or 'unknown'})",
            raw_content=payload,
            searchable_content=searchable_content.strip(),
            metadata={k: v for k, v in metadata.items() if v is not None},
            chunking_strategy=ChunkingStrategy.CODE
        )
