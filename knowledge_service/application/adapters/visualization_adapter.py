from typing import Dict, Any
from knowledge_service.application.adapters.base import BaseAdapter
from knowledge_service.domain.models.document import KnowledgeDocument
from knowledge_service.domain.models.enums import AgentType, DocumentType, ChunkingStrategy

class VisualizationAdapter(BaseAdapter):
    def adapt(self, payload: Dict[str, Any]) -> KnowledgeDocument:
        knowledge_id = self._get_or_generate_knowledge_id(payload)
        
        # Visualization typically has insights or chart descriptions
        searchable_content = ""
        desc = payload.get("chart_description", "")
        if desc:
            searchable_content += f"{desc}\n\n"
            
        insights = payload.get("insights", [])
        if insights:
            searchable_content += "Insights:\n"
            if isinstance(insights, list):
                for i in insights:
                    if isinstance(i, dict):
                        # Attempt to extract text from insight dict
                        searchable_content += f"- {i.get('text', str(i))}\n"
                    else:
                        searchable_content += f"- {i}\n"
            elif isinstance(insights, str):
                searchable_content += insights
                
        # If both are missing, grab whatever content we can
        if not searchable_content:
            searchable_content = payload.get("content", str(payload))
            
        metadata = {
            "task_id": payload.get("task_id")
        }
        
        return KnowledgeDocument(
            knowledge_id=knowledge_id,
            source_agent=AgentType.VISUALIZATION,
            document_type=DocumentType.OTHER,
            title=payload.get("title", "Visualization Insights"),
            raw_content=payload,
            searchable_content=searchable_content.strip(),
            metadata={k: v for k, v in metadata.items() if v is not None},
            chunking_strategy=ChunkingStrategy.CUSTOM
        )
