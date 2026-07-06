import logging
from typing import List
from schemas.document_structure import DocumentStructureGraph, DocumentSection

logger = logging.getLogger("inscriptor.section_resolver")

SECTION_PATTERNS = {
    "income_statement": [
        "consolidated statements of income",
        "statements of income"
    ],
    "cash_flow": [
        "consolidated statements of cash flows",
        "statements of cash flows"
    ],
    "balance_sheet": [
        "consolidated balance sheets",
        "balance sheets"
    ],
    "risks": [
        "item 1a",
        "risk factors"
    ],
    "strategy": [
        "item 1.",
        "business",
        "management discussion",
        "strategic"
    ],
    "introduction": [
        "introduction",
        "summary",
        "overview",
        "about"
    ],
    "installation": [
        "installation",
        "setup",
        "getting started",
        "quick start",
        "prerequisites"
    ],
    "usage": [
        "usage",
        "how to",
        "examples",
        "tutorial"
    ],
    "api": [
        "api",
        "reference",
        "endpoints",
        "methods"
    ],
    "configuration": [
        "configuration",
        "config",
        "settings",
        "environment",
        "options"
    ],
    "agenda": [
        "agenda",
        "topics"
    ],
    "decisions": [
        "decisions",
        "outcomes",
        "resolutions"
    ],
    "action_items": [
        "action items",
        "next steps",
        "follow up",
        "tasks"
    ],
    "changelog": [
        "changelog",
        "release notes",
        "version history",
        "what's new",
        "changes"
    ]
}

def resolve_sections(graph: DocumentStructureGraph, document_type: str) -> List[DocumentSection]:
    """Find specific sections that match the expected narratives for the document type."""
    logger.info(f"Running Section Resolver for {document_type}...")
    
    # Markdown document types have unpredictable section names —
    # always pass ALL sections to avoid silently dropping content.
    is_markdown = graph.raw_document.metadata.get("source") == "markdown_reader"
    if is_markdown:
        logger.info(f"Markdown source detected — passing all {len(graph.sections)} sections.")
        return graph.sections
    
    # Map document types to required targets
    if document_type == "annual_report":
        required_targets = ["risks", "strategy", "income_statement", "cash_flow", "balance_sheet"]
    elif document_type == "contract":
        required_targets = ["introduction", "strategy"] # Just guesses for now
    elif document_type == "invoice":
        required_targets = ["introduction"]
    elif document_type == "business_report":
        required_targets = ["introduction", "strategy"]
    elif document_type == "technical_doc":
        required_targets = ["introduction", "installation", "usage", "api", "configuration"]
    elif document_type == "meeting_notes":
        required_targets = ["introduction", "agenda", "decisions", "action_items"]
    elif document_type == "knowledge_doc":
        required_targets = ["introduction", "changelog"]
    else:
        # Fallback for unknown types
        required_targets = []
        
    if not required_targets:
        return graph.sections
        
    matched_sections = []
    for sec in graph.sections:
        title_lower = sec.title.lower()
        
        for target in required_targets:
            patterns = SECTION_PATTERNS.get(target, [])
            for pattern in patterns:
                if pattern in title_lower:
                    matched_sections.append(sec)
                    break
                    
    # Deduplicate
    unique_sections = []
    seen = set()
    for s in matched_sections:
        if s.section_id not in seen:
            seen.add(s.section_id)
            unique_sections.append(s)
            
    if not unique_sections:
        logger.warning(f"SectionResolver found no targeted sections for {document_type}. Falling back to all.")
        return graph.sections
        
    logger.info(f"Section Resolver matched {len(unique_sections)} out of {len(graph.sections)} sections.")
    return unique_sections
