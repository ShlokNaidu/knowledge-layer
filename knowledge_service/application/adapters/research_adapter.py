from typing import Dict, Any
from knowledge_service.application.adapters.base import BaseAdapter
from knowledge_service.domain.models.document import KnowledgeDocument
from knowledge_service.domain.models.enums import AgentType, DocumentType, ChunkingStrategy

class ResearchAdapter(BaseAdapter):
    def adapt(self, payload: Dict[str, Any]) -> KnowledgeDocument:
        knowledge_id = self._get_or_generate_knowledge_id(payload)
        
        # Research payload structure typically has executive_summary and findings
        searchable_content = ""
        exec_summary = payload.get("executive_summary", "")
        if exec_summary:
            searchable_content += f"# Executive Summary\n{exec_summary}\n\n"
            
        findings = payload.get("findings", [])
        if findings:
            searchable_content += "# Findings\n"
            if isinstance(findings, list):
                for f in findings:
                    searchable_content += f"- {f}\n"
            elif isinstance(findings, str):
                searchable_content += findings
                
        # If payload is just raw text in a generic structure
        if not searchable_content:
            searchable_content = payload.get("content", str(payload))
            
        doc_metadata = payload.get("metadata", {})
        metadata = {
            "task_id": payload.get("task_id"),
            **doc_metadata
        }
        
        return KnowledgeDocument(
            knowledge_id=knowledge_id,
            source_agent=AgentType.RESEARCH,
            document_type=DocumentType.REPORT,
            title=payload.get("title", "Research Report"),
            raw_content=payload,
            searchable_content=searchable_content.strip(),
            metadata={k: v for k, v in metadata.items() if v is not None},
            chunking_strategy=ChunkingStrategy.MARKDOWN
        )
