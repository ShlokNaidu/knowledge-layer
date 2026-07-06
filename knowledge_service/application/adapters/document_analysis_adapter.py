from typing import Dict, Any
from knowledge_service.application.adapters.base import BaseAdapter
from knowledge_service.domain.models.document import KnowledgeDocument
from knowledge_service.domain.models.enums import AgentType, DocumentType, ChunkingStrategy

class DocumentAnalysisAdapter(BaseAdapter):
    def adapt(self, payload: Dict[str, Any]) -> KnowledgeDocument:
        knowledge_id = self._get_or_generate_knowledge_id(payload)
        
        # Normalization Rules: Convert raw_tables to Markdown and append summary
        searchable_content = payload.get("document_summary", "")
        
        raw_tables = payload.get("raw_tables", [])
        for table in raw_tables:
            data = table.get("data", [])
            if data:
                # Convert list of dicts to Markdown table
                headers = list(data[0].keys())
                searchable_content += "\n\n| " + " | ".join(headers) + " |\n"
                searchable_content += "| " + " | ".join(["---"] * len(headers)) + " |\n"
                for row in data:
                    searchable_content += "| " + " | ".join(str(row.get(h, "")) for h in headers) + " |\n"
                    
        if not searchable_content.strip():
            searchable_content = payload.get("content", str(payload))
            
        # Metadata Extraction
        doc_metadata = payload.get("metadata", {})
        metadata = {
            "document_category": payload.get("document_category"),
            "author": doc_metadata.get("author"),
            "format": doc_metadata.get("format"),
            "task_id": payload.get("task_id"),
            **doc_metadata
        }
        
        # Extract dynamic chunking strategy from decision trace if available
        decision_trace = metadata.get("decision_trace", {})
        pipeline = decision_trace.get("chunking_pipeline", ["ADAPTIVE"])
        # Attempt to map the first pipeline stage to a strategy
        try:
            primary_strategy = ChunkingStrategy[pipeline[-1]]
        except (KeyError, IndexError):
            primary_strategy = ChunkingStrategy.ADAPTIVE

        # Document type fallback
        doc_type_str = payload.get("document_type", "OTHER").upper()
        try:
            doc_type = DocumentType[doc_type_str]
        except KeyError:
            doc_type = DocumentType.OTHER

        return KnowledgeDocument(
            knowledge_id=knowledge_id,
            source_agent=AgentType.DOCUMENT_ANALYSIS,
            document_type=doc_type,
            title=doc_metadata.get("title", "Document Analysis"),
            raw_content=payload,
            searchable_content=searchable_content.strip(),
            metadata={k: v for k, v in metadata.items() if v is not None},
            chunking_strategy=primary_strategy
        )
