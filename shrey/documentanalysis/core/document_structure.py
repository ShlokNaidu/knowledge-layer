"""
Inscriptor V5.1 — Phase 1: Parse Layer (Document Structure Engine)
Extracts raw physical truth from the document without any semantic interpretation.
"""

import logging
import re
from pathlib import Path
from typing import List
import fitz
import pdfplumber
import magic
import pikepdf
import os

from schemas.document_structure import RawDocument, DocPage, DocBlock, DocTable, DocLine, DocWord

logger = logging.getLogger("inscriptor.parse_layer")


# ─── Markdown Parsing Helpers ───────────────────────────────────

# Heading level → synthetic font size (matches PDF heading conventions)
_MD_HEADING_FONT_SIZE = {1: 24.0, 2: 20.0, 3: 16.0, 4: 14.0, 5: 13.0, 6: 12.0}

_RE_FENCED_CODE = re.compile(r"^(`{3,}|~{3,})(.*?)^\1", re.MULTILINE | re.DOTALL)
_RE_MD_HEADING = re.compile(r"^(#{1,6})\s+(.+)$")
_RE_MD_TABLE_ROW = re.compile(r"^\|(.+)\|$")
_RE_MD_TABLE_SEP = re.compile(r"^\|[\s:]*-{2,}[\s:]*")
_RE_MD_LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")
_RE_MD_IMAGE = re.compile(r"!\[([^\]]*)\]\([^)]+\)")
_RE_MD_BOLD_ITALIC = re.compile(r"\*{1,3}([^*]+)\*{1,3}")
_RE_MD_UNDERSC_BI = re.compile(r"_{1,3}([^_]+)_{1,3}")
_RE_MD_INLINE_CODE = re.compile(r"`([^`]+)`")
_RE_MD_STRIKETHROUGH = re.compile(r"~~([^~]+)~~")


def _strip_md_syntax(text: str) -> str:
    """Remove Markdown formatting syntax, keeping the plain text content."""
    text = _RE_MD_IMAGE.sub(r"\1", text)          # ![alt](url) → alt
    text = _RE_MD_LINK.sub(r"\1", text)            # [text](url) → text
    text = _RE_MD_STRIKETHROUGH.sub(r"\1", text)   # ~~text~~ → text
    text = _RE_MD_BOLD_ITALIC.sub(r"\1", text)     # ***text*** / **text** / *text* → text
    text = _RE_MD_UNDERSC_BI.sub(r"\1", text)      # ___text___ / __text__ / _text_ → text
    text = _RE_MD_INLINE_CODE.sub(r"\1", text)     # `code` → code
    return text.strip()


def _parse_md_table(lines: List[str]) -> tuple[List[List[str]], str]:
    """Parse a Markdown pipe-delimited table into cells and raw CSV."""
    rows = []
    for line in lines:
        # Skip separator rows like |---|---|
        if _RE_MD_TABLE_SEP.match(line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        rows.append(cells)
    
    # Build raw CSV representation
    raw_csv = "\n".join([",".join(row) for row in rows])
    return rows, raw_csv


def _parse_markdown_content(text: str) -> tuple[List[DocBlock], List[DocTable]]:
    """
    Parse Markdown text into structured DocBlocks and DocTables.
    
    Handles: headings, fenced code blocks, pipe tables, lists, and regular paragraphs.
    Strips Markdown syntax from prose text to give the LLM clean content.
    """
    blocks: List[DocBlock] = []
    tables: List[DocTable] = []
    block_idx = 0
    table_idx = 0

    # Step 1: Extract fenced code blocks and replace with placeholders
    code_blocks = {}
    def _replace_code_block(match):
        nonlocal block_idx
        placeholder = f"__CODE_BLOCK_{block_idx}__"
        lang = match.group(2).strip()
        code_content = match.group(0)
        # Remove the fence markers to get the code body
        fence = match.group(1)
        body_lines = code_content.split("\n")
        # Remove first line (```lang) and last line (```)
        body = "\n".join(body_lines[1:-1]) if len(body_lines) > 2 else ""
        code_blocks[placeholder] = (lang, body)
        block_idx += 1
        return placeholder

    processed_text = _RE_FENCED_CODE.sub(_replace_code_block, text)
    
    # Step 2: Process line by line
    lines = processed_text.split("\n")
    current_paragraph: List[str] = []
    current_table_lines: List[str] = []
    in_table = False
    i = 0

    def _flush_paragraph():
        nonlocal block_idx
        if not current_paragraph:
            return
        raw_text = "\n".join(current_paragraph)
        clean_text = _strip_md_syntax(raw_text)
        if clean_text:
            blocks.append(DocBlock(
                block_id=f"p0_b{block_idx}",
                page=1,
                bbox=(0.0, 0.0, 1.0, 0.0),
                text=clean_text,
                font_size_max=12.0,
                is_bold=False,
            ))
            block_idx += 1
        current_paragraph.clear()

    def _flush_table():
        nonlocal table_idx, block_idx
        if not current_table_lines:
            return
        cells, raw_csv = _parse_md_table(current_table_lines)
        if len(cells) >= 2:  # Need at least header + 1 data row
            tables.append(DocTable(
                table_id=f"p0_t{table_idx}",
                page=1,
                bbox=(0.0, 0.0, 1.0, 0.0),
                raw_csv=raw_csv,
                cells=cells,
            ))
            table_idx += 1
            # Also add a text block representation so the LLM sees the table content
            table_text = "Table: " + raw_csv.replace("\n", " | ")
            if len(table_text) > 500:
                table_text = table_text[:500] + "..."
            blocks.append(DocBlock(
                block_id=f"p0_b{block_idx}",
                page=1,
                bbox=(0.0, 0.0, 1.0, 0.0),
                text=table_text,
                font_size_max=12.0,
                is_bold=False,
            ))
            block_idx += 1
        current_table_lines.clear()

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Check for code block placeholder
        if stripped in code_blocks:
            _flush_paragraph()
            _flush_table()
            in_table = False
            lang, body = code_blocks[stripped]
            label = f"Code ({lang})" if lang else "Code"
            code_text = f"[{label}]\n{body}" if body else f"[{label}]"
            blocks.append(DocBlock(
                block_id=f"p0_b{block_idx}",
                page=1,
                bbox=(0.0, 0.0, 1.0, 0.0),
                text=code_text,
                font_size_max=11.0,
                is_bold=False,
            ))
            block_idx += 1
            i += 1
            continue

        # Check for heading
        heading_match = _RE_MD_HEADING.match(stripped)
        if heading_match:
            _flush_paragraph()
            _flush_table()
            in_table = False
            level = len(heading_match.group(1))
            title = _strip_md_syntax(heading_match.group(2))
            font_size = _MD_HEADING_FONT_SIZE.get(level, 12.0)
            blocks.append(DocBlock(
                block_id=f"p0_b{block_idx}",
                page=1,
                bbox=(0.0, 0.0, 1.0, 0.0),
                text=title,
                font_size_max=font_size,
                is_bold=True,
            ))
            block_idx += 1
            i += 1
            continue

        # Check for table row
        if _RE_MD_TABLE_ROW.match(stripped):
            if not in_table:
                _flush_paragraph()
                in_table = True
            current_table_lines.append(stripped)
            i += 1
            continue
        elif in_table:
            # End of table
            _flush_table()
            in_table = False
            # Don't increment i — reprocess this line

        # Empty line = paragraph break
        if not stripped:
            _flush_paragraph()
            i += 1
            continue

        # Regular text (including list items — keep them in the paragraph)
        current_paragraph.append(line)
        i += 1

    # Flush any remaining content
    _flush_paragraph()
    _flush_table()

    return blocks, tables



from pydantic import BaseModel

class DocumentFingerprint(BaseModel):
    mime_type: str
    page_count: int
    is_encrypted: bool
    image_page_ratio: float
    detected_language: str
    is_scanned_flag: bool

def _compute_fingerprint(file_path: str, fitz_doc: fitz.Document) -> DocumentFingerprint:
    try:
        from langdetect import detect
    except ImportError:
        detect = lambda text: "unknown"

    mime = "application/pdf"
    try:
        mime = magic.from_file(file_path, mime=True)
    except Exception:
        pass
        
    is_encrypted = False
    try:
        with pikepdf.Pdf.open(file_path) as pdf:
            is_encrypted = pdf.is_encrypted
    except Exception:
        pass
        
    page_count = len(fitz_doc)
    
    samples = [0, 9, 49]
    image_pages = 0
    sampled = 0
    for s in samples:
        if s < page_count:
            sampled += 1
            page = fitz_doc[s]
            if len(page.get_images()) > 0 and len(page.get_text("text").strip()) < 50:
                image_pages += 1
                
    ratio = image_pages / sampled if sampled > 0 else 0.0
    
    first_text = ""
    for i in range(min(page_count, 3)):
        first_text += fitz_doc[i].get_text("text") + " "
        if len(first_text) > 2000:
            break
    first_text = first_text[:2000].strip()
    
    lang = "unknown"
    if first_text:
        try:
            lang = detect(first_text)
        except Exception:
            lang = "unknown"
            
    return DocumentFingerprint(
        mime_type=mime,
        page_count=page_count,
        is_encrypted=is_encrypted,
        image_page_ratio=ratio,
        detected_language=lang,
        is_scanned_flag=ratio > 0.4
    )

def _process_doctr_page(ocr_page_result, page_index: int):
    blocks = []
    for j, block in enumerate(ocr_page_result.blocks):
        block_text = ""
        doc_lines = []
        for k, line in enumerate(block.lines):
            line_text = ""
            doc_words = []
            for l, word in enumerate(line.words):
                word_text = word.value
                line_text += word_text + " "
                w_geom = word.geometry
                w_bbox = (w_geom[0][0], w_geom[0][1], w_geom[1][0], w_geom[1][1])
                doc_words.append(DocWord(
                    word_id=f"p{page_index}_b{j}_l{k}_w{l}",
                    text=word_text, bbox=w_bbox, confidence=word.confidence
                ))
            line_text = line_text.strip()
            block_text += line_text + "\n"
            l_geom = line.geometry
            l_bbox = (l_geom[0][0], l_geom[0][1], l_geom[1][0], l_geom[1][1])
            doc_lines.append(DocLine(
                line_id=f"p{page_index}_b{j}_l{k}",
                text=line_text, bbox=l_bbox, words=doc_words
            ))
        block_text = block_text.strip()
        if block_text:
            geom = block.geometry
            bbox = (geom[0][0], geom[0][1], geom[1][0], geom[1][1])
            blocks.append(DocBlock(
                block_id=f"p{page_index}_b{j}",
                page=page_index + 1,
                bbox=bbox,
                text=block_text,
                font_size_max=12.0,
                is_bold=False,
                lines=doc_lines
            ))
    return blocks


async def parse_raw_document(file_path: str) -> RawDocument:
    """Phase 1: Parse the physical truth of the document."""
    logger.info(f"Phase 1: Parsing raw structure for {file_path}")
    
    doc_id = Path(file_path).stem
    ext = Path(file_path).suffix.lower()
    
    if ext in [".md", ".txt"]:
        # Handle Markdown and Text files with structure-aware parsing
        text = Path(file_path).read_text(encoding="utf-8", errors="replace")
        blocks, tables = _parse_markdown_content(text)

        pages: List[DocPage] = [DocPage(
            page_number=1,
            blocks=blocks,
            tables=tables,
            images=[],
        )]
        
        logger.info(
            f"Phase 1 Complete (Markdown): Extracted {len(blocks)} text blocks "
            f"and {len(tables)} tables."
        )
        from datetime import datetime
        metadata = {"source": "markdown_reader", "format": "md"}
        metadata["file"] = {
            "name": Path(file_path).name,
            "extension": ext,
            "size_bytes": os.path.getsize(file_path) if os.path.exists(file_path) else 0,
            "fingerprint": None,
            "parsed_at": datetime.utcnow().isoformat(),
        }
        return RawDocument(
            doc_id=doc_id,
            metadata=metadata,
            pages=pages,
        )
    
    if ext in [".png", ".jpg", ".jpeg", ".tiff", ".bmp"]:
        # Handle Image with DocTR OCR Adapter
        from parsers.doctr_parser import DoctrParser
        from schemas.ocr_contract import OCRException
        
        try:
            parser = DoctrParser()
            result = parser.parse(file_path)
        except OCRException as e:
            logger.error(f"OCR Pipeline failed: {e}")
            raise  # Fail loudly
        
        pages = []
        
        if result.raw_result is not None:
            for i, page in enumerate(result.raw_result.pages):
                blocks = []
                for j, block in enumerate(page.blocks):
                    block_text = ""
                    doc_lines = []
                    for k, line in enumerate(block.lines):
                        line_text = ""
                        doc_words = []
                        for l, word in enumerate(line.words):
                            word_text = word.value
                            line_text += word_text + " "
                            
                            w_geom = word.geometry
                            w_bbox = (w_geom[0][0], w_geom[0][1], w_geom[1][0], w_geom[1][1])
                            
                            doc_words.append(DocWord(
                                word_id=f"p{i}_b{j}_l{k}_w{l}",
                                text=word_text,
                                bbox=w_bbox,
                                confidence=word.confidence
                            ))
                            
                        line_text = line_text.strip()
                        block_text += line_text + "\n"
                        
                        l_geom = line.geometry
                        l_bbox = (l_geom[0][0], l_geom[0][1], l_geom[1][0], l_geom[1][1])
                        
                        doc_lines.append(DocLine(
                            line_id=f"p{i}_b{j}_l{k}",
                            text=line_text,
                            bbox=l_bbox,
                            words=doc_words
                        ))
                        
                    block_text = block_text.strip()
                    
                    if block_text:
                        geom = block.geometry
                        # geometry is ((xmin, ymin), (xmax, ymax)) with values 0 to 1
                        bbox = (geom[0][0], geom[0][1], geom[1][0], geom[1][1])
                        blocks.append(DocBlock(
                            block_id=f"p{i}_b{j}",
                            page=i + 1,
                            bbox=bbox,
                            text=block_text,
                            font_size_max=12.0,
                            is_bold=False,
                            lines=doc_lines
                        ))
                
                pages.append(DocPage(
                    page_number=i + 1,
                    blocks=blocks,
                    tables=[],
                    images=[]
                ))
        else:
            page_texts = result.text.split("\n\n") if result.text else []
            
            for i, text in enumerate(page_texts):
                blocks = []
                lines = text.split("\n")
                for j, line in enumerate(lines):
                    line = line.strip()
                    if line:
                        blocks.append(DocBlock(
                            block_id=f"p{i}_b{j}",
                            page=i + 1,
                            bbox=(0.0, 0.0, 0.0, 0.0),
                            text=line,
                            font_size_max=12.0,
                            is_bold=False
                        ))
                
                pages.append(DocPage(
                    page_number=i + 1,
                    blocks=blocks,
                    tables=[],
                    images=[]
                ))
            
        logger.info(f"Phase 1 Complete (OCR Adapter): Extracted {len(pages)} pages.")
        from datetime import datetime
        metadata = {"source": "ocr_adapter"}
        metadata["file"] = {
            "name": Path(file_path).name,
            "extension": ext,
            "size_bytes": os.path.getsize(file_path) if os.path.exists(file_path) else 0,
            "fingerprint": None,
            "parsed_at": datetime.utcnow().isoformat(),
        }
        return RawDocument(
            doc_id=doc_id,
            metadata=metadata,
            pages=pages
        )
    
    fitz_doc = fitz.open(file_path)
    metadata = fitz_doc.metadata or {}
    
    fingerprint = _compute_fingerprint(file_path, fitz_doc)
    metadata["fingerprint"] = fingerprint.model_dump()
    is_globally_scanned = fingerprint.is_scanned_flag
    
    pdf_toc = fitz_doc.get_toc()
    if pdf_toc:
        metadata["pdf_toc"] = pdf_toc
    
    pages = []
    
    # We use pdfplumber for tables, fitz for text blocks
    with pdfplumber.open(file_path) as plumber_doc:
        for page_num in range(len(fitz_doc)):
            fitz_page = fitz_doc[page_num]
            plumber_page = plumber_doc.pages[page_num]
            
            uncertainty_flags = {}
            raw_text = fitz_page.get_text("text")
            char_count = len(raw_text.strip())
            images = fitz_page.get_images()
            
            garbage_chars = raw_text.count("(cid:") + raw_text.count("\uFFFD")
            garbage_density = garbage_chars / char_count if char_count > 0 else 0.0
            
            needs_ocr = False
            if is_globally_scanned:
                needs_ocr = True
                uncertainty_flags["ocr_fallback"] = "globally_scanned"
            elif char_count < 50 and len(images) > 0:
                needs_ocr = True
                uncertainty_flags["ocr_fallback"] = "low_char_count_with_images"
            elif garbage_density > 0.02:
                needs_ocr = True
                uncertainty_flags["ocr_fallback"] = f"high_garbage_density_{garbage_density:.2f}"
            
            if needs_ocr:
                from parsers.doctr_parser import DoctrParser
                import tempfile
                import uuid
                pix = fitz_page.get_pixmap(dpi=150)
                
                request_id = uuid.uuid4().hex
                with tempfile.TemporaryDirectory(prefix=f"inscriptor_{request_id}_") as tmpdir:
                    tmp_path = Path(tmpdir) / f"page_{page_num}.png"
                    pix.save(str(tmp_path))
                    try:
                        parser = DoctrParser()
                        ocr_res = parser.parse(str(tmp_path))
                        blocks = []
                        if ocr_res.raw_result and len(ocr_res.raw_result.pages) > 0:
                            blocks = _process_doctr_page(ocr_res.raw_result.pages[0], page_num)
                        else:
                            page_texts = ocr_res.text.split("\n\n") if ocr_res.text else []
                            for j, line in enumerate(page_texts):
                                if line.strip():
                                    blocks.append(DocBlock(
                                        block_id=f"p{page_num}_b{j}",
                                        page=page_num + 1,
                                        bbox=(0.0, 0.0, 0.0, 0.0),
                                        text=line.strip(),
                                        font_size_max=12.0,
                                        is_bold=False
                                    ))
                        
                        pages.append(DocPage(
                            page_number=page_num + 1,
                            blocks=blocks,
                            tables=[],
                            images=[],
                            uncertainty_flags=uncertainty_flags
                        ))
                    except Exception as e:
                        logger.error(f"OCR failed for page {page_num}: {e}")
                continue  # Skip standard extraction for this page

            
            # Extract Tables FIRST
            tables = []
            table_idx = 0
            
            plumber_tables = plumber_page.find_tables()
            table_bboxes = []
            for t in plumber_tables:
                cells = t.extract()
                # Remove None cells and strip whitespace
                cleaned_cells = [[str(c).replace('\n', ' ').strip() if c is not None else "" for c in row] for row in cells]
                # Filter out completely empty rows
                cleaned_cells = [row for row in cleaned_cells if any(cell.strip() for cell in row)]
                raw_csv = "\n".join([" | ".join(row) for row in cleaned_cells])
                
                tables.append(DocTable(
                    table_id=f"p{page_num}_t{table_idx}",
                    page=page_num + 1,
                    bbox=t.bbox, # x0, top, x1, bottom
                    raw_csv=raw_csv,
                    cells=cleaned_cells
                ))
                table_bboxes.append(t.bbox)
                table_idx += 1

            # Extract Text Blocks
            blocks = []
            page_dict = fitz_page.get_text("dict")
            block_idx = 0
            
            def is_in_table(block_bbox, table_bboxes):
                bx0, by0, bx1, by1 = block_bbox
                for (tx0, ty0, tx1, ty1) in table_bboxes:
                    # check for intersection
                    # two rects intersect if not (one is entirely to the left, right, top, bottom)
                    if not (bx1 <= tx0 or bx0 >= tx1 or by1 <= ty0 or by0 >= ty1):
                        return True
                return False

            for b in page_dict.get("blocks", []):
                if b.get("type") == 0:  # Text block
                    bbox = b.get("bbox")
                    if is_in_table(bbox, table_bboxes):
                        continue
                    
                    block_text = ""
                    max_size = 0.0
                    is_bold = False
                    
                    for line in b.get("lines", []):
                        for span in line.get("spans", []):
                            block_text += span.get("text", "") + " "
                            if span.get("size", 0) > max_size:
                                max_size = span.get("size")
                            if "bold" in span.get("font", "").lower():
                                is_bold = True
                    
                    block_text = block_text.strip()
                    if block_text:
                        blocks.append(DocBlock(
                            block_id=f"p{page_num}_b{block_idx}",
                            page=page_num + 1,
                            bbox=bbox,
                            text=block_text,
                            font_size_max=max_size,
                            is_bold=is_bold
                        ))
                        block_idx += 1
                        
            # Inject Tables as Text Blocks so LLM sees them properly
            for t in tables:
                blocks.append(DocBlock(
                    block_id=t.table_id + "_block",
                    page=t.page,
                    bbox=t.bbox,
                    text="Table Data:\n" + t.raw_csv,
                    font_size_max=12.0,
                    is_bold=False
                ))
            
            # Sort blocks logically (top to bottom)
            blocks.sort(key=lambda b: b.bbox[1])
                
            pages.append(DocPage(
                page_number=page_num + 1,
                blocks=blocks,
                tables=tables,
                images=[], # Img extraction can be added later if needed
                uncertainty_flags=uncertainty_flags
            ))
            
    fitz_doc.close()
    
    from datetime import datetime
    metadata["file"] = {
        "name": Path(file_path).name,
        "extension": ext,
        "size_bytes": os.path.getsize(file_path) if os.path.exists(file_path) else 0,
        "fingerprint": fingerprint.model_dump() if fingerprint else None,
        "parsed_at": datetime.utcnow().isoformat(),
    }
    
    logger.info(f"Phase 1 Complete: Extracted {len(pages)} pages.")
    return RawDocument(
        doc_id=doc_id,
        metadata=metadata,
        pages=pages
    )
