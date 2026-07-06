"""
Inscriptor V7 — Structure Engine

Builds a deterministic Document Structure Graph (TOC, sections, headers)
from the raw document blocks. NO LLM ALLOWED.
"""

import logging
import re
from typing import List, Dict, Any
from schemas.document_structure import RawDocument, DocumentStructureGraph, DocumentSection, DocBlock

logger = logging.getLogger("inscriptor.structure_engine")

def build_structure_graph(raw_doc: RawDocument) -> DocumentStructureGraph:
    """
    Analyzes blocks to find logical sections using a hyper-fast TOC Locator.
    """
    logger.info(f"Building Document Structure Graph for {raw_doc.doc_id} using TOC Locator")
    
    is_markdown = raw_doc.metadata.get("source") == "markdown_reader"
    
    if is_markdown:
        return _build_markdown_structure(raw_doc)
    
    return _build_pdf_structure(raw_doc)


def _build_markdown_structure(raw_doc: RawDocument) -> DocumentStructureGraph:
    """
    Build structure graph from Markdown documents.
    Uses is_bold (heading) blocks as section delimiters.
    Heading level is derived from font_size_max (24→L1, 20→L2, 16→L3, etc).
    """
    sections: List[DocumentSection] = []
    current_section = None
    
    # Map font_size back to heading level
    FONT_TO_LEVEL = {24.0: 1, 20.0: 2, 16.0: 3, 14.0: 4, 13.0: 5, 12.0: 6}
    
    for page in raw_doc.pages:
        for block in page.blocks:
            text = block.text.strip()
            
            if block.is_bold and len(text) < 200:
                # This is a Markdown heading — start a new section
                if current_section:
                    current_section.end_page = page.page_number
                    sections.append(current_section)
                
                level = FONT_TO_LEVEL.get(block.font_size_max, 2)
                
                current_section = DocumentSection(
                    section_id=f"sec_{len(sections)}",
                    title=text,
                    level=level,
                    start_page=page.page_number,
                    end_page=page.page_number,
                    text_content="",
                    table_ids=[t.table_id for t in page.tables],
                )
            else:
                if current_section:
                    current_section.text_content += text + "\n"
                else:
                    # Content before the first heading
                    current_section = DocumentSection(
                        section_id="sec_intro",
                        title="Introduction",
                        level=1,
                        start_page=page.page_number,
                        end_page=page.page_number,
                        text_content=text + "\n",
                        table_ids=[t.table_id for t in page.tables],
                    )
    
    if current_section:
        current_section.end_page = raw_doc.pages[-1].page_number if raw_doc.pages else 1
        sections.append(current_section)
    
    toc_entries = [{"title": s.title, "page": s.start_page, "level": s.level} for s in sections]
    
    logger.info(f"Markdown Structure Graph built: {len(sections)} sections identified.")
    
    return DocumentStructureGraph(
        raw_document=raw_doc,
        sections=sections,
        toc_entries=toc_entries,
    )


from collections import Counter

def _build_pdf_structure(raw_doc: RawDocument) -> DocumentStructureGraph:
    """Build structure graph from PDF/image documents using native TOC or dynamic font heuristics."""
    sections: List[DocumentSection] = []
    current_section = None
    
    is_ocr = raw_doc.metadata.get("source") == "ocr_adapter"
    pdf_toc = raw_doc.metadata.get("pdf_toc", [])
    
    # Pre-compute a global queue for native TOC if it exists
    expected_toc_queue = []
    if pdf_toc:
        for entry in pdf_toc:
            lvl, title, pagenum = entry[0], entry[1], entry[2]
            # Ignore synthetic/garbage TOC entries often inserted by PDF generators
            if title.strip().lower() in ["blank page", ""]:
                continue
            expected_toc_queue.append({"level": lvl, "title": title, "target_page": pagenum})
        
        # If the TOC was entirely garbage, clear it to force heuristic fallback
        if not expected_toc_queue:
            pdf_toc = []
            
    # If no TOC, compute base font size for heuristics
    base_font_size = 12.0
    if not pdf_toc and not is_ocr:
        font_tallies = Counter()
        for page in raw_doc.pages:
            for block in page.blocks:
                if block.text.strip():
                    font_tallies[round(block.font_size_max, 1)] += len(block.text)
        if font_tallies:
            base_font_size = font_tallies.most_common(1)[0][0]
            
    # Iterate through blocks and segment
    for page in raw_doc.pages:
        # Clean up stale TOC entries before evaluating blocks
        if pdf_toc:
            while expected_toc_queue and page.page_number > expected_toc_queue[0]["target_page"] + 1:
                stale = expected_toc_queue.pop(0)
                logger.info(f"TOC_TRACE | STALE ENTRY CLEANED: {stale['title']!r} (Target: {stale['target_page']}, Current: {page.page_number})")
                
        for block in page.blocks:
            text = block.text.strip()
            if not text:
                continue
                
            is_header = False
            header_level = 1
            header_title = text
            
            if pdf_toc:
                # If we have a native TOC, check against 15 expected entries in case one was missed or there are synthetic entries.
                # This prevents getting permanently stuck if multiple headings are missed or slightly mangled.
                for idx, expected in enumerate(expected_toc_queue[:15]):
                    expected_title = expected["title"]
                    # Log precisely what is evaluated
                    len_cond = len(text) > 4
                    text_cond = (expected_title.lower() in text.lower() or text.lower() in expected_title.lower())
                    page_cond = page.page_number >= expected["target_page"] - 1
                    match_result = len_cond and text_cond and page_cond
                    
                    logger.info(f"TOC_TRACE | Page {page.page_number} | Block: {text[:30]!r} | Expected: {expected_title!r} | TargetPage: {expected['target_page']} | Match: {match_result} (L:{len_cond} T:{text_cond} P:{page_cond})")

                    # If block text is a strong match to the TOC title and we are near its target page
                    if match_result:
                        is_header = True
                        header_level = expected["level"]
                        header_title = expected_title
                        # Pop this entry and any skipped ones
                        expected_toc_queue = expected_toc_queue[idx + 1:]
                        logger.info(f"TOC_TRACE | POPPED queue up to index {idx}. Queue length now: {len(expected_toc_queue)}")
                        break
            else:
                # Fallback to Font Heuristics (only for non-OCR)
                if not is_ocr and len(text) < 200 and len(text.split()) < 20:
                    # Not just a number (page numbers)
                    if not re.match(r"^\d+$", text):
                        block_font_size = round(block.font_size_max, 1)
                        if block_font_size > base_font_size + 1.0:
                            is_header = True
                        elif block_font_size >= base_font_size and block.is_bold:
                            is_header = True
                            
            if is_header:
                if current_section:
                    current_section.end_page = page.page_number
                    sections.append(current_section)
                    
                current_section = DocumentSection(
                    section_id=f"sec_{len(sections)}",
                    title=header_title,
                    level=header_level,
                    start_page=page.page_number,
                    end_page=page.page_number,
                    text_content="",
                    table_ids=[t.table_id for t in page.tables]
                )
            else:
                if current_section:
                    current_section.text_content += text + "\n"
                else:
                    current_section = DocumentSection(
                        section_id="sec_intro",
                        title="Introduction",
                        level=1,
                        start_page=page.page_number,
                        end_page=page.page_number,
                        text_content=text + "\n",
                        table_ids=[t.table_id for t in page.tables]
                    )
                    
    if current_section:
        current_section.end_page = raw_doc.pages[-1].page_number if raw_doc.pages else 1
        sections.append(current_section)
        
    toc_entries = [{"title": s.title, "page": s.start_page, "level": s.level} for s in sections]
    
    logger.info(f"Structure Graph built: {len(sections)} sections identified (Native TOC: {bool(pdf_toc)}).")
    
    return DocumentStructureGraph(
        raw_document=raw_doc,
        sections=sections,
        toc_entries=toc_entries
    )
