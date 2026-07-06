import math
import asyncio
from typing import List
from knowledge_service.services.llm.base_provider import BaseLLMProvider

class TrueHierarchicalSummarizer:
    """
    Implements true recursive summarization.
    Level 1: Chunk summaries -> Level 2: Section summaries
    -> Level 3: Chapter summaries -> Level 4: Document Summary -> Executive Summary.
    Supports fallback to extractive summarization if LLM fails or is unavailable.
    """
    def __init__(self, llm_provider: BaseLLMProvider = None):
        self.llm_provider = llm_provider
        
    async def _summarize_list(self, texts: List[str], max_batch: int = 5) -> List[str]:
        if not self.llm_provider:
            # Fallback extractive logic: just take first few sentences
            return [t.split('.')[0] + '.' for t in texts]
            
        summaries = []
        for i in range(0, len(texts), max_batch):
            batch = texts[i:i+max_batch]
            batch_summaries = []
            for t in batch:
                prompt = f"Summarize the following text concisely:\n\n{t}"
                try:
                    res = await self.llm_provider.generate(prompt)
                    batch_summaries.append(res)
                except Exception:
                    # Fallback on failure
                    batch_summaries.append(t.split('.')[0] + '.')
            summaries.extend(batch_summaries)
        return summaries

    async def summarize_hierarchical(self, chunks: List[str]) -> str:
        """
        Executes a bottom-up map-reduce style summarization.
        """
        if not chunks:
            return ""
            
        if len(chunks) == 1:
            res = await self._summarize_list(chunks)
            return res[0]
            
        current_level = chunks
        
        while len(current_level) > 1:
            # Group into sections (e.g., combine every 3 summaries)
            group_size = 3
            next_level = []
            for i in range(0, len(current_level), group_size):
                group = current_level[i:i+group_size]
                combined = " ".join(group)
                next_level.append(combined)
                
            # Summarize the combined sections
            current_level = await self._summarize_list(next_level)
            
        # Final executive summary
        return current_level[0]
