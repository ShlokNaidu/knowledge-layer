from typing import List
from schemas.document_structure import RawDocument
from schemas.chunk import DocumentChunk
import logging

logger = logging.getLogger("inscriptor.chunking_engine")

# Graceful spacy loading — never run network calls at import time.
# If spacy or the model is missing, chunking falls back to simple paragraph splitting.
# Add `python -m spacy download en_core_web_sm` to your Dockerfile or bootstrap script.
try:
    import spacy
    _nlp = spacy.load("en_core_web_sm")
except (ImportError, OSError):
    _nlp = None
    logger.warning(
        "spacy or en_core_web_sm model not available — "
        "chunking will use paragraph-based fallback. "
        "Install with: python -m spacy download en_core_web_sm"
    )


def _fallback_chunk_document(doc: RawDocument) -> List[DocumentChunk]:
    """Simple paragraph-based chunking when spacy is unavailable."""
    chunks = []
    chunk_idx = 0
    for page in doc.pages:
        for block in page.blocks:
            paragraphs = [p.strip() for p in block.text.split("\n\n") if p.strip()]
            if not paragraphs:
                paragraphs = [block.text.strip()] if block.text.strip() else []
            for para in paragraphs:
                if para:
                    chunks.append(DocumentChunk(
                        chunk_id=f"chunk_{chunk_idx}",
                        text=para,
                        archetype=getattr(block, "archetype", "PROSE_NARRATIVE"),
                        source_pages=[page.page_number]
                    ))
                    chunk_idx += 1
    return chunks


def chunk_document(doc: RawDocument) -> List[DocumentChunk]:
    """Phase 2: Archetype-aware chunking."""
    logger.info("Chunking document...")

    # Fallback if spacy is unavailable
    if _nlp is None:
        chunks = _fallback_chunk_document(doc)
        logger.info(f"Created {len(chunks)} chunks (paragraph fallback, no spacy).")
        return chunks

    chunks = []
    chunk_idx = 0
    
    current_sentences = []
    current_pages = set()
    current_archetype = None
    
    for page in doc.pages:
        for block in page.blocks:
            arch = getattr(block, "archetype", "PROSE_NARRATIVE")
            
            if arch in ("TABULAR_DATA", "VISUAL_CHART", "HEADER_BOILERPLATE"):
                # Flush prose
                if current_sentences:
                    text = " ".join([s.text for s in current_sentences])
                    chunks.append(DocumentChunk(
                        chunk_id=f"chunk_{chunk_idx}",
                        text=text,
                        archetype=current_archetype or "PROSE_NARRATIVE",
                        source_pages=list(current_pages)
                    ))
                    chunk_idx += 1
                    current_sentences = []
                    current_pages.clear()
                    
                if arch != "HEADER_BOILERPLATE":
                    chunks.append(DocumentChunk(
                        chunk_id=f"chunk_{chunk_idx}",
                        text=block.text,
                        archetype=arch,
                        source_pages=[page.page_number]
                    ))
                    chunk_idx += 1
                continue
                
            # It's PROSE or LEGAL
            doc_spacy = _nlp(block.text)
            for sent in doc_spacy.sents:
                if not current_archetype:
                    current_archetype = arch
                elif current_archetype != arch:
                    # Flush on archetype change
                    text = " ".join([s.text for s in current_sentences])
                    if text.strip():
                        chunks.append(DocumentChunk(
                            chunk_id=f"chunk_{chunk_idx}",
                            text=text,
                            archetype=current_archetype,
                            source_pages=list(current_pages)
                        ))
                        chunk_idx += 1
                    current_sentences = []
                    current_pages.clear()
                    current_archetype = arch
                    
                current_sentences.append(sent)
                current_pages.add(page.page_number)
                
                if len(current_sentences) >= 6: # 5-8 sentences
                    text = " ".join([s.text for s in current_sentences])
                    chunks.append(DocumentChunk(
                        chunk_id=f"chunk_{chunk_idx}",
                        text=text,
                        archetype=current_archetype,
                        source_pages=list(current_pages)
                    ))
                    chunk_idx += 1
                    
                    # 50-token sliding overlap -> roughly 2 sentences.
                    current_sentences = current_sentences[-2:]
                    current_pages = {page.page_number}
                    
    if current_sentences:
        text = " ".join([s.text for s in current_sentences])
        if text.strip():
            chunks.append(DocumentChunk(
                chunk_id=f"chunk_{chunk_idx}",
                text=text,
                archetype=current_archetype or "PROSE_NARRATIVE",
                source_pages=list(current_pages)
            ))
        
    logger.info(f"Created {len(chunks)} chunks.")
    return chunks
