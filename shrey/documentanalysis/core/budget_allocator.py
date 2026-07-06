"""
Inscriptor V7 — Section Strategy & Budget Allocator

Filters irrelevant sections and allocates strict token budgets to the remaining
high-value sections based on the document type. NO LLM ALLOWED.
"""

import logging
from typing import List, Dict
import re
from dataclasses import dataclass
from schemas.document_structure import DocumentStructureGraph, DocumentSection
from schemas.taxonomy import DocumentClassification
from core.section_resolver import resolve_sections

logger = logging.getLogger("inscriptor.budget_allocator")

class AllocatedSection:
    def __init__(self, section: DocumentSection, budget_tokens: int, priority: int):
        self.section = section
        self.budget_tokens = budget_tokens
        self.priority = priority

@dataclass
class SectionBatch:
    sections: List[AllocatedSection]
    total_budget_tokens: int

# Priority mapping for Annual Reports (10-K)
ANNUAL_REPORT_KEYWORDS = {
    r"financial\s+statements": 100,
    r"management.*discussion": 90,
    r"risk\s+factors": 80,
    r"business": 50,
    r"legal\s+proceedings": 40,
    r"properties": 30,
    r"market": 20
}

# Priority mapping for Contracts
CONTRACT_KEYWORDS = {
    r"parties": 100,
    r"term.*termination": 90,
    r"indemni": 80,
    r"liability": 80,
    r"confidential": 70,
    r"governing\s+law": 60,
    r"signature": 50,
    r"introduction": 40
}

def get_batch_token_budget(model: str) -> int:
    from config import GROQ_MODEL_LIMITS
    limits = GROQ_MODEL_LIMITS.get(model, {"tpm": 14000})
    tpm = limits["tpm"]
    
    # Heuristic for max completion tokens based on TPM constraints
    if tpm >= 12000:
        max_completion = 4096
    elif tpm <= 8000:
        max_completion = 1500
    else:
        max_completion = 2000
        
    overhead_tokens = 1200 # System prompt + schema + formatting overhead
    
    # Calculate the maximum safe content budget per batch
    safe_budget = max(500, tpm - max_completion - overhead_tokens)
    
    # Cap at 15,000 to prevent context-loss in very long chunks, even if TPM is 70k
    return min(15000, safe_budget)

def allocate_budget(
    structure_graph: DocumentStructureGraph, 
    classification: DocumentClassification, 
    model: str,
    max_total_tokens: int = 10000,
    max_batches: int = 20
) -> List[SectionBatch]:
    """
    Selects relevant sections and distributes the token budget, grouping them into batches to reduce LLM calls.
    """
    batch_token_budget = get_batch_token_budget(model)
    logger.info(f"Allocating budget for {classification.document_type} (Max {max_total_tokens} tokens, Batch {batch_token_budget})")
    
    # 1. Select specific sections using Section Resolver
    sections = resolve_sections(structure_graph, classification.document_type)
    if not sections:
        return []
        
    # 2. Score sections based on text density (since we know they are all relevant now)
    scored_sections = []
    for sec in sections:
        priority = 50
        
        # Drop zero-priority boilerplate (e.g. table of contents if explicitly labeled)
        title_lower = sec.title.lower()
        if re.search(r"table\s+of\s+contents", title_lower):
            priority = 0
            
        if priority > 0:
            scored_sections.append((priority, sec))
            
    # 3. Sort by priority
    scored_sections.sort(key=lambda x: x[0], reverse=True)
    
    # 4. Allocate budget
    allocated = []
    total_priority = sum(p for p, _ in scored_sections) or 1
    
    # Base allocation to ensure no section gets 0 if it's selected
    min_budget = 500 
    
    for priority, sec in scored_sections:
        # Prevent allocating budget to empty sections
        full_text = sec.title + "\n" + sec.text_content
        text_len_tokens = len(full_text) // 4
        if text_len_tokens < 5:
            continue
            
        raw_budget = int(max_total_tokens * (priority / total_priority))
        budget = max(min_budget, min(raw_budget, text_len_tokens + 500)) # Don't give 4000 tokens to a 500 token section
        
        allocated.append(AllocatedSection(section=sec, budget_tokens=budget, priority=priority))
        
    # 5. Pack allocated sections into batches
    batches: List[SectionBatch] = []
    current: List[AllocatedSection] = []
    current_tokens = 0
    
    for alloc in allocated:
        sec_tokens = alloc.budget_tokens
        if current and current_tokens + sec_tokens > batch_token_budget:
            batches.append(SectionBatch(sections=current, total_budget_tokens=current_tokens))
            current = []
            current_tokens = 0
        current.append(alloc)
        current_tokens += sec_tokens
        
    if current:
        batches.append(SectionBatch(sections=current, total_budget_tokens=current_tokens))
        
    # 6. Apply safety cap to drop long tails of pathological documents
    final_batches = batches[:max_batches]
    
    logger.info(f"Allocated budget to {sum(len(b.sections) for b in final_batches)} sections across {len(final_batches)} batches.")
    return final_batches
