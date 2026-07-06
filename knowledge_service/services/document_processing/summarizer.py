class HierarchicalSummarizer:
    """
    Extractive summarizer suitable for ingestion pipelines.
    Extracts the first few paragraphs as a representative summary.
    Designed so that a future LLM summarizer can be swapped in here.
    """
    def summarize(self, text: str) -> str:
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        
        # Extractive approach: take the first 3 non-empty paragraphs
        if len(paragraphs) <= 3:
            return "\n\n".join(paragraphs)
            
        summary = "\n\n".join(paragraphs[:3])
        return summary
