from dataclasses import dataclass, asdict
from typing import Optional
import re
from core.schema_keys import StateKeys

@dataclass
class Chunk:
    chunk_id:        str        # f"{doc_id}_{section_idx}_{chunk_idx}"
    text:            str        # the actual chunk text
    section_header:  str        # nearest ancestor heading text
    section_depth:   int        # heading level (1 = H1, 2 = H2, etc.)
    page_number:     Optional[int]  # None for Markdown sources
    char_offset:     int        # character position in original document
    word_count:      int
    source_type:     str        # "prose" | "table" | "list"


def chunk_node(state: dict) -> dict:
    raw_doc    = state[StateKeys.RAW_DOCUMENT]
    struct     = state[StateKeys.STRUCTURE_GRAPH]
    tables     = state.get(StateKeys.TABLE_INTELLIGENCE, {})
    taxonomy   = state.get(StateKeys.DETERMINISTIC_TAXONOMY, {})

    chunks = []
    doc_id = taxonomy.get("document_id", "doc")

    for section_idx, section in enumerate(struct.sections):
        header       = section.title
        depth        = section.level
        page         = section.start_page
        section_text = section.text_content

        # Split section text into prose chunks at semantic boundaries
        prose_chunks = _semantic_split(section_text, max_words=200)
        for chunk_idx, text in enumerate(prose_chunks):
            if not text.strip():
                continue
            chunks.append(Chunk(
                chunk_id       = f"{doc_id}_{section_idx}_{chunk_idx}",
                text           = text.strip(),
                section_header = header,
                section_depth  = depth,
                page_number    = page,
                char_offset    = section_text.find(text),
                word_count     = len(text.split()),
                source_type    = "prose",
            ))

    # Inject tables as structured chunks
    if isinstance(tables, list):
        for tbl_idx, tbl in enumerate(tables):
            formatted = _format_table_chunk(tbl)
            if formatted:
                chunks.append(Chunk(
                    chunk_id       = f"{doc_id}_tbl_{tbl_idx}",
                    text           = formatted,
                    section_header = getattr(tbl, "section_header", ""),
                    section_depth  = 0,
                    page_number    = getattr(tbl, "page_number", None),
                    char_offset    = 0,
                    word_count     = len(formatted.split()),
                    source_type    = "table",
                ))
    else:
        for tbl_idx, (tbl_key, tbl) in enumerate(tables.items()):
            formatted = _format_table_chunk(tbl)
            if formatted:
                chunks.append(Chunk(
                    chunk_id       = f"{doc_id}_tbl_{tbl_idx}",
                    text           = formatted,
                    section_header = tbl.get("section_header", "") if isinstance(tbl, dict) else getattr(tbl, "section_header", ""),
                    section_depth  = 0,
                    page_number    = tbl.get("page_number") if isinstance(tbl, dict) else getattr(tbl, "page_number", None),
                    char_offset    = 0,
                    word_count     = len(formatted.split()),
                    source_type    = "table",
                ))

    state[StateKeys.SCORED_CHUNKS] = [asdict(c) for c in chunks]
    if "metrics" in state:
        state["metrics"].setdefault("steps", []).append({"step": "chunk_node", "total_chunks": len(chunks)})
    return state


def _semantic_split(text: str, max_words: int = 200) -> list[str]:
    """Split only on paragraph boundaries. Never bisect a sentence."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks, current, current_words = [], [], 0
    for para in paragraphs:
        pw = len(para.split())
        if current_words + pw > max_words and current:
            chunks.append("\n\n".join(current))
            current, current_words = [], 0
        current.append(para)
        current_words += pw
    if current:
        chunks.append("\n\n".join(current))
    return chunks


def _format_table_chunk(tbl) -> str:
    """Format a table dict or object as a compact text block for TF-IDF and LLM context."""
    if isinstance(tbl, dict):
        rows = tbl.get("rows", [])
        headers = tbl.get("headers", [])
    else:
        rows = getattr(tbl, "structured_data", [])
        headers = list(rows[0].keys()) if rows and isinstance(rows[0], dict) else []
        
    if not rows:
        return ""
    lines = []
    if headers:
        lines.append(" | ".join(str(h) for h in headers))
        lines.append("-" * 40)
    for row in rows[:20]:   # cap at 20 rows per chunk
        if isinstance(row, dict):
            lines.append(" | ".join(str(v) for v in row.values()))
        elif isinstance(row, list):
            lines.append(" | ".join(str(v) for v in row))
    return "\n".join(lines)
