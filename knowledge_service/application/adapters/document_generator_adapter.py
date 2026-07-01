from typing import Dict, Any
from knowledge_service.application.adapters.base import BaseAdapter
from knowledge_service.domain.models.document import KnowledgeDocument
from knowledge_service.domain.models.enums import AgentType, DocumentType, ChunkingStrategy

class DocumentGeneratorAdapter(BaseAdapter):
    def adapt(self, payload: Dict[str, Any]) -> KnowledgeDocument:
        knowledge_id = self._get_or_generate_knowledge_id(payload)
        
        # Generator payloads often have metadata.answers.knowledge_package
        metadata_block = payload.get("metadata", {})
        answers = metadata_block.get("answers", {})
        knowledge_package = answers.get("knowledge_package", {})
        
        searchable_content = ""
        summary = knowledge_package.get("summary", "")
        if summary:
            searchable_content += f"# Summary\n{summary}\n\n"
            
        action_items = knowledge_package.get("action_items", [])
        if action_items:
            searchable_content += "# Action Items\n"
            for item in action_items:
                searchable_content += f"- {item}\n"
                
        insights = answers.get("insights", [])
        if insights:
            searchable_content += "\n# Insights\n"
            for insight in insights:
                title = insight.get("title", "")
                desc = insight.get("description", "")
                if title or desc:
                    searchable_content += f"**{title}**: {desc}\n"
                    
        if not searchable_content.strip():
            searchable_content = payload.get("content", str(payload))
                    
        # Extract Standard Metadata
        metadata = {
            "task_id": payload.get("task_id")
        }
        
        return KnowledgeDocument(
            knowledge_id=knowledge_id,
            source_agent=AgentType.DOCUMENT_GENERATOR,
            document_type=DocumentType.REPORT,
            title="Generated Document",
            raw_content=payload,
            searchable_content=searchable_content.strip(),
            metadata={k: v for k, v in metadata.items() if v is not None},
            chunking_strategy=ChunkingStrategy.RECURSIVE
        )
