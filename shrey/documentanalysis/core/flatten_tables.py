"""
Table pre-flattener for document_intelligence pipeline.

Problem this solves
--------------------
raw_tables (as produced by the `tables` step) represents each row as a dict
whose KEYS are the column headers and whose VALUES are that row's cells.
Because the header text is repeated as a dict key on every single row, and
because un-labelled columns fall back to placeholders like "col_7", the
table representation that gets handed to the LLM extractor is enormously
redundant:

  - the full header string is repeated once per row (this is most of the
    35k-token blowup we measured on the Form 4 case)
  - blank cells still carry their full header key
  - there is no single canonical header row, so the model has no choice but
    to re-read the (truncated, sometimes-different) header text out of
    every row to figure out what a "col_7" even means

This module runs BEFORE any LLM call. It is pure, deterministic code:
zero tokens, zero model latency. It turns each raw_table into:

  {
    "table_id": "p0_t1",
    "headers": ["1. Name and Address...", "...", "5. Relationship...", ...],
    "rows": [["", "", "Table I - ...", ...], [...], ...]
  }

i.e. ONE header list, stored once, plus rows of bare values with no key
repetition at all. This is a generic, schema-free transform -- it does not
know or care what a "Form 4" or "policy document" is, so it works the same
way across the ~3-10 document types the pipeline needs to support. Nothing
about field names is hardcoded.

It also resolves the "col_7"-style placeholder headers (which appear when
the original table had a blank/merged header cell) by carrying forward the
nearest real header to the left when one exists in the row above it, the
same way a human reading a grid with merged header cells would. If no
better signal exists, the placeholder is kept as-is rather than guessed.
"""

from __future__ import annotations

import re
from typing import Any


PLACEHOLDER_HEADER_RE = re.compile(r"^col_\d+$")


def _shorten_header(header: str, max_words: int = 8) -> str:
    """
    Long-form PDF table headers often carry an entire block of boilerplate
    (e.g. the full reporting-person address block) because the source PDF's
    column 1 header cell visually spans the whole form. Truncate to the
    leading clause, which is what actually identifies the column, and drop
    the rest. This is purely a presentation trim for the prompt -- the full
    original header is preserved in raw_tables for any downstream code that
    still wants it.
    """
    header = " ".join(header.split())  # collapse whitespace/newlines
    words = header.split(" ")
    if len(words) <= max_words:
        return header
    # Prefer cutting at the first sentence-like boundary (e.g. '*', ':', or
    # the start of a parenthetical) within the word budget, else hard-cut.
    truncated = " ".join(words[:max_words])
    for cut_char in ("*", ":"):
        if cut_char in truncated:
            return truncated.split(cut_char)[0].strip()
    return truncated.strip() + "…"


def _canonical_headers(raw_rows: list[dict[str, Any]]) -> list[str]:
    """
    Collect the union of keys across all rows for one raw_table, preserving
    first-seen order. This becomes the single canonical header list instead
    of repeating header text on every row.
    """
    headers: list[str] = []
    seen = set()
    for row in raw_rows:
        for key in row.keys():
            if key not in seen:
                seen.add(key)
                headers.append(key)
    return headers


def _row_looks_like_header(values: list[Any]) -> bool:
    """
    Heuristic: a row 'looks like a header' if most of its non-empty cells
    are short, non-numeric label-ish text (e.g. 'Code', 'V', 'Expiration
    Date', '4. Transaction Code (Instr. 8)') rather than actual transaction
    data (dates, dollar amounts, share counts). We don't need this to be
    perfect -- it only governs whether a leading row gets folded into the
    header instead of kept as a data row, and a wrong call here costs
    nothing but a slightly less-clean header (no data is lost either way,
    since flatten keeps row order otherwise).
    """
    non_empty = [v for v in values if isinstance(v, str) and v.strip()]
    if not non_empty:
        return False
    numeric_like = re.compile(r"^\$?[\d,]+\.?\d*$|^\d{1,2}/\d{1,2}/\d{2,4}$")
    label_like_count = sum(1 for v in non_empty if not numeric_like.match(v.strip()))
    return label_like_count / len(non_empty) >= 0.8


def _promote_header_rows(raw_headers: list[str], raw_rows: list[dict[str, Any]]) -> tuple[list[str], list[dict[str, Any]]]:
    """
    When the dict-key headers are placeholders ('col_N') with no usable
    anchor, the *real* header text is often sitting in the first one or two
    data rows instead (the source PDF had a multi-line header that the
    table extractor split into separate rows rather than separate keys).

    If column 0's header is a real label but most other columns are
    placeholders, AND the leading row(s) look like header text rather than
    data, fold those leading rows into the header (joining multi-row
    headers with ' / ') and drop them from the data rows so they are not
    misread as a transaction.
    """
    placeholder_ratio = sum(1 for h in raw_headers if PLACEHOLDER_HEADER_RE.match(h)) / max(len(raw_headers), 1)
    if placeholder_ratio < 0.5 or not raw_rows:
        return raw_headers, raw_rows  # dict-key headers are already mostly real; nothing to promote

    promoted = list(raw_headers)
    consumed = 0
    for row in raw_rows[:2]:
        values = [row.get(h, "") for h in raw_headers]
        if not _row_looks_like_header(values):
            break
        for i, v in enumerate(values):
            if isinstance(v, str) and v.strip():
                promoted[i] = v.strip() if not promoted[i] or PLACEHOLDER_HEADER_RE.match(promoted[i]) else f"{promoted[i]} / {v.strip()}"
        consumed += 1

    remaining_rows = raw_rows[consumed:]
    return promoted, remaining_rows


def _find_nearest_real_header_left(headers: list[str], index: int) -> str | None:
    """Walk left from `index` and return the nearest non-placeholder header."""
    for j in range(index - 1, -1, -1):
        if not PLACEHOLDER_HEADER_RE.match(headers[j]):
            return headers[j]
    return None


def _recover_label_for_column(header_key: str, raw_rows: list[dict[str, Any]]) -> str | None:
    """
    Look at the values under one placeholder column across the first few
    rows. If the first non-empty value looks like a short label (<= 4 words,
    no digits) rather than data, treat it as the recovered sub-header text
    that was split onto its own physical row in the source PDF (e.g. 'Code',
    'V', 'Price' sitting under a merged header like 'Transaction Code').
    """
    for row in raw_rows[:3]:
        val = row.get(header_key)
        if isinstance(val, str) and val.strip():
            text = val.strip()
            words = text.split()
            looks_like_label = len(words) <= 4 and not any(ch.isdigit() for ch in text)
            return text if looks_like_label else None
        # if the cell is blank, keep looking at the next row for this same column
    return None


def _dedupe_placeholder_headers(headers: list[str], raw_rows: list[dict[str, Any]]) -> list[str]:
    """
    Replace 'col_N' placeholder headers with a real label when one can be
    recovered from the data itself: many of these forms put the *real*
    sub-header text as a *value* in an early row (the header is split across
    two physical rows in the source PDF, e.g. 'Code' / 'V' / 'Amount' sitting
    under a merged 'Transaction Code (Instr. 8)' header).

    Each placeholder column is resolved independently against its OWN
    nearest real header to the left -- not a shared running pointer -- so
    sibling placeholder columns (col_5, col_6, col_7...) each get their own
    correct anchor instead of all collapsing onto the same label.
    """
    resolved = list(headers)

    for i, h in enumerate(headers):
        if not PLACEHOLDER_HEADER_RE.match(h):
            continue

        anchor = _find_nearest_real_header_left(headers, i)
        candidate_label = _recover_label_for_column(h, raw_rows)

        if candidate_label and anchor:
            resolved[i] = f"{anchor} / {candidate_label}"
        elif candidate_label:
            resolved[i] = candidate_label
        # else: leave placeholder as-is, do not guess

    return resolved


def _is_effectively_blank_row(values: list[Any]) -> bool:
    return all((v is None or (isinstance(v, str) and v.strip() == "")) for v in values)


def flatten_raw_table(raw_table: dict[str, Any], drop_blank_rows: bool = True) -> dict[str, Any]:
    """
    Convert one raw_table entry (table_id + type + data[list of row-dicts])
    into a flattened {table_id, type, headers, rows} structure.

    This is the single function the pipeline should call right after the
    `tables` step and before the `extract` step.
    """
    table_id = raw_table.get("table_id")
    table_type = raw_table.get("type")
    raw_rows = raw_table.get("data", [])

    # Strip any pre-existing __trace__ metadata at this stage -- it is
    # extraction provenance, not table structure, and has no business
    # being re-serialized into every row of the *input* to extraction.
    cleaned_rows = []
    for row in raw_rows:
        cleaned_rows.append({k: v for k, v in row.items() if k != "__trace__"})

    raw_headers = _canonical_headers(cleaned_rows)  # original keys, in first-seen order
    promoted_headers, remaining_rows = _promote_header_rows(raw_headers, cleaned_rows)

    headers = _dedupe_placeholder_headers(promoted_headers, remaining_rows)
    headers = [_shorten_header(h) for h in headers]

    flat_rows = []
    for row in remaining_rows:
        values = [row.get(h, "") for h in raw_headers]
        if drop_blank_rows and _is_effectively_blank_row(values):
            continue
        flat_rows.append(values)

    return {
        "table_id": table_id,
        "type": table_type,
        "headers": headers,
        "rows": flat_rows,
    }


def flatten_all_tables(raw_tables: list[dict[str, Any]], drop_blank_rows: bool = True) -> list[dict[str, Any]]:
    """Apply flatten_raw_table across every table the `tables` step produced."""
    return [flatten_raw_table(t, drop_blank_rows=drop_blank_rows) for t in raw_tables]


def render_for_prompt(flattened_tables: list[dict[str, Any]]) -> str:
    """
    Render flattened tables as compact pipe-delimited text for inclusion in
    the LLM extraction prompt -- this is the token-cheap representation
    that replaces the old per-row, header-repeating JSON.

    Example output for one table:

        TABLE p0_t1 (Transactional)
        HEADERS: Title of Security | Transaction Date | Transaction Code | Amount | A/D | Price | Amount Owned | Ownership Form
        ROW 1: Common Stock | 06/08/2026 |  | S |  | 2,500 | D | $412.45 | 51,967.7595(1) | D

    No header text is repeated per row. Blank rows are already dropped by
    flatten_raw_table. This alone removes the dominant source of redundant
    tokens we measured in the Form 4 extraction step.
    """
    blocks = []
    for t in flattened_tables:
        header_line = " | ".join(h.strip() for h in t["headers"])
        if not t["rows"]:
            blocks.append(f"TABLE {t['table_id']} ({t['type']})\nHEADERS: {header_line}\n(no data rows present in this table)")
            continue
        lines = [f"TABLE {t['table_id']} ({t['type']})", f"HEADERS: {header_line}"]
        for i, row in enumerate(t["rows"], start=1):
            row_line = " | ".join(str(v).strip() for v in row)
            lines.append(f"ROW {i}: {row_line}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


if __name__ == "__main__":
    # Smoke test against the structure observed in the uploaded raw_tables.
    sample_raw_tables = [
        {
            "table_id": "p0_t0",
            "type": "Transactional",
            "data": [
                {"OMB APPROVAL": "OMB Number: 3235-0287 Estimated average burden hours per response: 0.5"}
            ],
        },
        {
            "table_id": "p0_t1",
            "type": "Transactional",
            "data": [
                {
                    "1. Name and Address of Reporting Person* Numoto Takeshi ...": "1. Title of Security (Instr. 3)",
                    "col_1": "2. Transaction Date (Month/Day/Year)",
                    "col_4": "3. Transaction Code (Instr. 8)",
                    "col_6": "4. Securities Acquired (A) or Disposed Of (D)",
                },
                {
                    "1. Name and Address of Reporting Person* Numoto Takeshi ...": "",
                    "col_1": "",
                    "col_4": "Code",
                    "col_5": "V",
                    "col_6": "Amount",
                    "col_7": "(A) or (D)",
                    "col_8": "Price",
                },
                {
                    "1. Name and Address of Reporting Person* Numoto Takeshi ...": "Common Stock",
                    "col_1": "06/08/2026",
                    "col_4": "S",
                    "col_6": "2,500",
                    "col_7": "D",
                    "col_8": "$412.45",
                    "col_11": "51,967.7595(1)",
                    "col_12": "D",
                },
            ],
        },
    ]

    flattened = flatten_all_tables(sample_raw_tables)
    print(render_for_prompt(flattened))
    print()
    print("--- token-relevant stats ---")
    import json
    before_chars = len(json.dumps(sample_raw_tables))
    after_chars = len(render_for_prompt(flattened))
    print(f"raw_tables JSON chars:   {before_chars}")
    print(f"flattened prompt chars: {after_chars}")
    print(f"reduction: {100 * (1 - after_chars / before_chars):.1f}%")
