"""
Inscriptor V7 — Document Type Router

Pure Python keyword-based router. NO LLM call.
Classifies documents by scanning text for domain-specific keywords.
"""

import logging
import re
from schemas.taxonomy import DocumentClassification

logger = logging.getLogger("inscriptor.core.router")

# Keyword patterns with weights. Higher weight = stronger signal.
DOCUMENT_PATTERNS: dict[str, list[tuple[str, float]]] = {
    "sec_filing": [
        (r"\bform\s+4\b", 5.0),
        (r"\bform\s+10-q\b", 5.0),
        (r"\bform\s+8-k\b", 5.0),
        (r"\bsec\b", 2.0),
        (r"\bsecurities\s+and\s+exchange\s+commission\b", 3.0),
        (r"\bschedule\s+13d\b", 5.0),
        (r"\bstatement\s+of\s+changes\s+in\s+beneficial\s+ownership\b", 5.0),
    ],
    "invoice": [
        (r"\binvoice\b", 3.0),
        (r"\btax\s+invoice\b", 5.0),
        (r"\bbill\s+to\b", 2.0),
        (r"\binvoice\s*(no|number|#|date)\b", 4.0),
        (r"\bgstin\b", 2.0),
        (r"\bgrand\s+total\b", 1.5),
    ],
    "purchase_order": [
        (r"\bpurchase\s+order\b", 5.0),
        (r"\bpo\s*(no|number|#|date)\b", 4.0),
        (r"\bdelivery\s+(date|address)\b", 2.0),
    ],
    "contract": [
        (r"\bmaster services agreement\b", 10.0),
        (r"\bnon-disclosure agreement\b", 10.0),
        (r"\bthis agreement is entered into\b", 5.0),
        (r"\bterms and conditions\b", 3.0),
        (r"\bin witness whereof\b", 3.0),
    ],
    "legislation": [
        (r"\bfinance bill\b", 10.0),
        (r"\bact of parliament\b", 10.0),
        (r"\benacted by parliament\b", 8.0),
        (r"\bamendment act\b", 5.0),
        (r"\bgazette of india\b", 5.0),
    ],
    "resume": [
        (r"\bresume\b|\bcurriculum\s+vitae\b|\bcv\b", 5.0),
        (r"\beducation\b", 2.0),
        (r"\bskills\b", 2.0),
    ],
    "policy": [
        (r"\bpolicy\b", 3.0),
        (r"\bcoverage\b", 2.0),
        (r"\bpremium\b", 2.5),
    ],
    "business_report": [
        (r"\bexecutive\s+summary\b", 3.0),
        (r"\boperational\s+assessment\b", 2.0),
    ],
    "annual_report": [
        (r"\bannual\s+report\b", 5.0),
        (r"\bform\s+10-k\b", 5.0),
        (r"\bconsolidated\s+statements\b", 3.0),
    ],
    "earnings_report": [
        (r"\bearnings\s+report\b", 4.0),
        (r"\bquarterly\s+results\b", 4.0),
    ],
    "bank_statement": [
        (r"\bbank\s+statement\b", 5.0),
        (r"\baccount\s+statement\b", 4.0),
        (r"\bopening\s+balance\b", 3.0),
    ],
    "technical_doc": [
        (r"\breadme\b", 5.0),
        (r"\binstallation\b", 3.0),
        (r"\bapi\s+reference\b", 4.0),
        (r"\bapi\b", 2.0),
        (r"\bendpoint(s)?\b", 3.0),
        (r"\bgetting\s+started\b", 4.0),
        (r"\bdocumentation\b", 2.0),
        (r"\bsetup\b", 2.0),
        (r"\btutorial\b", 3.0),
        (r"\busage\b", 2.0),
        (r"\bconfiguration\b", 2.0),
        (r"\bprerequisites\b", 2.5),
        (r"\bnpm\s+install\b", 3.0),
        (r"\bpip\s+install\b", 3.0),
        (r"\bprd\b", 4.0),
        (r"\bsrs\b", 4.0),
        (r"\bintegration\s+guide\b", 5.0),
        (r"\barchitecture\b", 3.0),
    ],
    "meeting_notes": [
        (r"\bmeeting\s+notes\b", 5.0),
        (r"\bmeeting\s+minutes\b", 5.0),
        (r"\bagenda\b", 3.0),
        (r"\battendees\b", 3.0),
        (r"\baction\s+items\b", 4.0),
        (r"\bdecisions\s+made\b", 3.0),
        (r"\bminutes\b", 2.0),
        (r"\bnext\s+meeting\b", 2.5),
    ],
    "knowledge_doc": [
        (r"\bchangelog\b", 4.0),
        (r"\brelease\s+notes\b", 4.0),
        (r"\bfaq\b", 4.0),
        (r"\bknowledge\s+base\b", 5.0),
        (r"\bwiki\b", 3.0),
        (r"\bnotes\b", 1.5),
        (r"\bversion\s+history\b", 3.0),
        (r"\bbreaking\s+changes\b", 3.0),
    ],
}

CATEGORY_MAP = {
    "Transactional": ["invoice", "purchase_order", "receipt"],
    "Financial": ["bank_statement", "annual_report", "earnings_report"],
    "Regulatory": ["sec_filing", "compliance_document"],
    "Legal": ["contract", "policy", "legislation", "legal"],
    "Research": ["market_research", "business_report", "strategy_document", "whitepaper", "meeting_notes", "knowledge_doc"],
    "Technical": ["technical_doc"],
    "HR": ["resume"],
    "Unknown": ["unknown"]
}

STRATEGY_MAP = {
    "Transactional": "MultiModalExtraction",
    "Financial": "MultiModalExtraction",
    "Regulatory": "FormExtraction",
    "Legal": "ClauseExtraction",
    "Research": "NarrativeSynthesis",
    "Technical": "NarrativeSynthesis",
    "HR": "MultiModalExtraction",
    "Unknown": "NarrativeSynthesis"
}

def route_document(text: str, hint: str | None = None) -> DocumentClassification:
    """Classify document into Level 1 (Domain), Level 2 (Type), and Level 3 (Strategy)."""
    best_type = "unknown"
    confidence = 0.0

    if hint and hint in DOCUMENT_PATTERNS:
        best_type = hint
        confidence = 1.0
    else:
        text_lower = text[:15000].lower() # Scan first 15k chars for routing
        scores: dict[str, float] = {}
        for doc_type, patterns in DOCUMENT_PATTERNS.items():
            score = 0.0
            for pattern, weight in patterns:
                matches = re.findall(pattern, text_lower)
                if matches:
                    score += min(len(matches), 2) * weight
            scores[doc_type] = score

        if any(s > 0 for s in scores.values()):
            sorted_types = sorted(scores.keys(), key=lambda k: scores[k], reverse=True)
            best_type = sorted_types[0]
            confidence = min(0.99, scores[best_type] / 10.0)
            
            if scores[best_type] < 3.0:
                best_type = "unknown"
                confidence = 0.0

    domain = "Unknown"
    for cat, types in CATEGORY_MAP.items():
        if best_type in types:
            domain = cat
            break
            
    strategy = STRATEGY_MAP.get(domain, "NarrativeSynthesis")

    logger.info(f"Routed -> Domain: {domain}, Type: {best_type}, Strategy: {strategy}")
    return DocumentClassification(
        domain=domain,
        document_type=best_type,
        strategy=strategy,
        confidence=confidence
    )

import statistics
from collections import defaultdict
from typing import List, Tuple
from schemas.document_structure import DocPage, DocBlock

ARCHETYPES = ["PROSE_NARRATIVE", "TABULAR_DATA", "LEGAL_CLAUSE", "HEADER_BOILERPLATE", "VISUAL_CHART", "MIXED"]

def classify_page_blocks(pages: List[DocPage]) -> List[DocPage]:
    """
    Classify blocks into archetypes and deduplicate HEADER_BOILERPLATE.
    """
    # 1. Identify potential headers/footers based on position and repetition
    header_candidates = defaultdict(list)
    footer_candidates = defaultdict(list)
    
    for page in pages:
        page_height = 1.0 # Assuming normalized coords or we can just use relative position if absolute
        for b in page.blocks:
            # Simple check if bbox is normalized (0 to 1) or points.
            # Assuming points typical for A4 is ~842. If normalized, height is 1.0.
            # We'll compute relative to the page max y.
            max_y = max((blk.bbox[3] for blk in page.blocks), default=1.0)
            if max_y == 0: max_y = 1.0
            
            y_center = (b.bbox[1] + b.bbox[3]) / 2.0
            rel_y = y_center / max_y
            
            if rel_y < 0.1:
                header_candidates[b.text].append(b)
            elif rel_y > 0.9:
                footer_candidates[b.text].append(b)
                
    # Boilerplate texts are those appearing on 5+ pages
    boilerplate_texts = set()
    for text, blocks in header_candidates.items():
        if len(set(b.page for b in blocks)) >= 5:
            boilerplate_texts.add(text)
    for text, blocks in footer_candidates.items():
        if len(set(b.page for b in blocks)) >= 5:
            boilerplate_texts.add(text)
            
    for page in pages:
        filtered_blocks = []
        for b in page.blocks:
            if b.text in boilerplate_texts:
                # Discard boilerplate
                continue
                
            # Classify archetype
            archetype = "PROSE_NARRATIVE"
            
            # Use bbox-entropy if lines/words are available
            if hasattr(b, "lines") and b.lines:
                y_variances = []
                for line in b.lines:
                    if hasattr(line, "words") and len(line.words) > 1:
                        ymins = [w.bbox[1] for w in line.words]
                        if len(ymins) >= 2:
                            y_variances.append(statistics.variance(ymins))
                            
                if y_variances:
                    avg_var = sum(y_variances) / len(y_variances)
                    # Low variance = tabular data row alignment
                    if avg_var < 2.0:  # Threshold depends on coord scale
                        archetype = "TABULAR_DATA"
                        
            # Legal clause check
            if re.search(r'\b(shall|whereas|hereinafter|hereto)\b', b.text, re.IGNORECASE):
                archetype = "LEGAL_CLAUSE"
                
            # Assume table if it came from table extraction
            if b.block_id.endswith("_block") and "Table Data:" in b.text:
                archetype = "TABULAR_DATA"
                
            # Add archetype to block
            b.archetype = archetype
            
            filtered_blocks.append(b)
            
        page.blocks = filtered_blocks
        
    return pages

