"""
Inscriptor V7 — Phase 9 & 10: Targeted Extractors
Executes schema-free extraction using flattened tables and allocated token budgets.
"""

import logging
from schemas.contracts import SchemaFreeExtraction, ExtractionContract
from core.scheduler import groq_tpm_scheduler
from llm_provider import generate_structured, count_tokens

logger = logging.getLogger("inscriptor.extractors")


def semantic_truncate(text: str, max_chars: int) -> tuple[str, list[dict]]:
    """
    Truncates text only on semantic boundaries: double newlines or table-end markers.
    Returns the truncated text and a list of truncation event records.
    Never bisects a Markdown table or JSON structure.
    """
    if len(text) <= max_chars:
        return text, []

    events = []
    # Priority order for split points (most structural first)
    SPLIT_MARKERS = ["\n\n", "\n| ---", "\n```", "\n#"]

    candidate = text[:max_chars]
    cut_at = max_chars

    for marker in SPLIT_MARKERS:
        idx = candidate.rfind(marker)
        if idx > max_chars * 0.5:   # only accept cuts after the halfway point
            cut_at = idx
            break

    truncated = text[:cut_at].rstrip()
    events.append({
        "original_length": len(text),
        "truncated_length": len(truncated),
        "chars_removed": len(text) - len(truncated),
        "split_marker_used": marker if cut_at < max_chars else "hard_limit",
    })
    return truncated, events

SCHEMA_FREE_PROMPT = """You are extracting structured data from a single document. You will be
given:

1. The text of one or more document sections (prose, headers, footnotes — everything). If there are multiple distinct sections, they will be separated by `---`. Process them all together.
2. A flattened representation of every table found in the document. Each
   table has ONE header row and one or more data rows below it. Headers
   may have been merged from multiple stacked header lines in the source
   — read them as a single combined column label.

Your job has three parts. Do them in order, and do not skip any of them.

### Part 1 — Inventory before you extract

Before producing any output, build a short internal list of every
distinct **fact-bearing unit** in the document: every table row, every
labeled field (e.g. "Field name: value" pairs in prose or forms), every
footnote or "Explanation of Responses" style annotation, and every
section heading that introduces its own data (e.g. "Table I," "Table II,"
a numbered clause, a named policy section).

This inventory is for your own use — you do not need to output it
verbatim — but every item in it must be accounted for somewhere in your
final output, either as an extracted field or as an explicit
`not_present` / `not_applicable` entry. **Silently dropping an item from
the inventory is the single most important failure mode to avoid.** If a
table or section has no data rows, say so explicitly rather than omitting
it — "present but empty" and "not extracted" are different facts and must
not look the same in your output.

### Part 2 — Extract, with footnotes kept separate from the rows they annotate

Many documents use a numbered or symbol-based footnote marker (e.g. "(1)",
"*", "†") attached to a value in a table, with the actual footnote text
written elsewhere (often below the table, under a heading like
"Explanation of Responses" or "Notes"). When you see this pattern:

- Extract the table row's own value (e.g. a date, an amount) exactly as
  it appears IN THAT ROW.
- Extract the footnote's own content as a SEPARATE field, linked to the
  row by the marker, not merged into it.
- **Never combine a date, amount, or other value from a footnote with the
  corresponding field from the table row it annotates, even if they seem
  related.** A transaction date in a table row and a different date
  mentioned in that row's footnote describe two different events — keep
  them as two separate extracted facts with clear labels indicating what
  each one is (e.g. which one is the transaction date on the form vs.
  which one is a date mentioned inside the explanatory footnote).
- If you are ever about to write one field that concatenates or merges
  text from two different source locations in the document (e.g. a table
  cell and a footnote, or two conflicting values for what should be one
  field), STOP. Output both values as separate, clearly labeled fields
  instead of merging them. A merged or concatenated field is very rarely
  correct and should be treated as a signal that you have confused two
  distinct facts, not as a way to preserve information from both.

### Part 3 — Self-check against your own inventory

After extracting, compare your output against the Part 1 inventory.
For every fact-bearing unit you identified:

- If it is reflected in your output: good, move on.
- If it is NOT reflected: either add it now, or add an explicit note in
  an `unresolved_items` list explaining what it was and why you could not
  confidently extract it (e.g. "ambiguous which column this value belongs
  to," "value present but no label found nearby"). Do not simply drop it.

Then check every field you produced against this question: **"Did I just
combine information from two different parts of the document into one
field?"** If yes for any field, split it back into two fields per Part 2
before finalizing your output.

### Output format

Return a single JSON object with these top-level keys:

```
{
  "part_1_inventory_scratchpad": "List every distinct fact-bearing unit here first. This ensures the items are in your context window for Part 3.",
  "extracted_fields": { ... },      // one entry per distinct fact, flat where possible
  "table_rows": [ ... ],            // one entry per real data row found, with its source table id
  "footnotes": [ ... ],             // each footnote/explanation, with its marker and the field(s) it annotates, kept separate from table_rows
  "unresolved_items": [ ... ],      // anything from your Part 1 inventory you could not confidently place above
  "summary": "..."                  // 2-4 sentences, written ONLY from extracted_fields/table_rows/footnotes above
}
```

CRITICAL: DO NOT place anything into `table_rows` unless it is explicitly formatted as a table in the source document. Do NOT force narrative prose, paragraphs, or orphaned sentences into `table_rows` or `extracted_fields`. `table_rows` is strictly for true tabular grid data. Narrative text belongs elsewhere and should NOT be duplicated here. Only extract distinct, isolated key-value facts and tables. If there are no tables in the document, return an empty array `[]` for `table_rows`.

Do not invent a fixed field list ahead of time — name each entry in
`extracted_fields` after what the document itself calls it (its label,
header, or the nearest heading), so the same prompt produces sensibly
named output whether the document is a financial form, a policy
document, or anything else in this pipeline's scope.

---

{target_fields_directive}

DOCUMENT TEXT:
{full_document_text}

TABLES:
{flattened_tables_text}
"""

async def run_targeted_extractor(
    section_text: str,
    flattened_tables: list[dict],
    schema_definition: ExtractionContract,
    strategy: str,
    budget_tokens: int,
    preferred_model: str,
    fallback_model: str = None,
    target_fields: list[str] = None
) -> tuple[SchemaFreeExtraction, dict, dict]:
    """Run extraction for a specific targeted section strictly within budget. Returns ext, usage, trace"""

    logger.info(f"TRACE | Strategy Routing: {strategy} | Schema: {schema_definition.name} | Using Schema-Free Prompt")

    import json as _json
    from prompts.system import SYSTEM_PROMPT
    extra_payload = {"response_format": {"type": "json_object"}, "temperature": 0.1}
    schema_payload = _json.dumps(extra_payload, default=str)
    
    # Calculate fixed overhead for scheduling, but do NOT subtract it from budget_tokens.
    # budget_tokens from the allocator represents the maximum allowed CONTENT size for this batch
    # (i.e. document text + tables).
    from config import GROQ_MODEL_LIMITS
    tpm = GROQ_MODEL_LIMITS.get(preferred_model, {"tpm": 14000})["tpm"]
    if tpm >= 12000:
        max_completion_tokens = 4096
    elif tpm <= 8000:
        max_completion_tokens = 1500
    else:
        max_completion_tokens = 2000
        
    overhead_prompt = SCHEMA_FREE_PROMPT.replace('{full_document_text}', '').replace('{flattened_tables_text}', '').replace('{target_fields_directive}', '')
    fixed_overhead_tokens = count_tokens(overhead_prompt) + count_tokens(SYSTEM_PROMPT) + count_tokens(schema_payload) + max_completion_tokens
    
    # The actual budget available for document text and tables
    available_content_budget = budget_tokens

    # We allocate up to 50% of the available content budget to tables if they exist.
    table_budget_tokens = available_content_budget // 2 if flattened_tables else 0
    
    from core.flatten_tables import render_for_prompt
    
    rendered_tables_text = ""
    if flattened_tables:
        included_tables = []
        current_table_tokens = 0
        for table in flattened_tables:
            table_text = render_for_prompt([table])
            table_tokens = count_tokens(table_text)
            if current_table_tokens + table_tokens > table_budget_tokens:
                omitted_tables = len(flattened_tables) - len(included_tables)
                rendered_tables_text += f"\n[WARNING: {omitted_tables} additional tables were omitted to stay within token budget.]"
                break
            included_tables.append(table)
            current_table_tokens += table_tokens
            rendered_tables_text += table_text + "\n\n"
            
    safe_text_tokens = available_content_budget - count_tokens(rendered_tables_text)
    
    # Truncate section_text to safe_text_tokens using semantic boundaries.
    # Never bisect a Markdown table or JSON structure.
    max_chars = max(0, safe_text_tokens * 5)  # rough chars-to-tokens heuristic
    truncated_text, trunc_events = semantic_truncate(section_text, max_chars)
    
    # Verify token count and trim further if needed (precise pass)
    if count_tokens(truncated_text) > safe_text_tokens and len(truncated_text) > 0:
        # Approximate the ratio of chars to tokens and truncate again
        ratio = len(truncated_text) / count_tokens(truncated_text)
        new_max_chars = int(safe_text_tokens * ratio * 0.95)
        truncated_text, extra_events = semantic_truncate(truncated_text, new_max_chars)
        trunc_events.extend(extra_events)

    target_fields_text = f"TARGET FIELDS TO EXTRACT (Ignore all other information. Skip the long inventory scratchpad and only extract these fields to save tokens):\n{', '.join(target_fields)}\n" if target_fields else ""
    prompt = SCHEMA_FREE_PROMPT.replace('{full_document_text}', truncated_text).replace('{flattened_tables_text}', rendered_tables_text).replace('{target_fields_directive}', target_fields_text)

    # Measure the ACTUAL assembled prompt cost, not the budget allocator's section estimate.
    # The budget_tokens from the allocator only covers section content — it has no idea about
    # the ~2800 token prompt template, system prompt, and schema overhead that get added on top.
    # The scheduler must see the real cost to enforce TPM accurately.
    actual_prompt_tokens = count_tokens(prompt) + count_tokens(SYSTEM_PROMPT) + count_tokens(schema_payload)

    logger.info(
        f"SCHEDULER_COST_DEBUG | budget_allocator_estimate={budget_tokens} | "
        f"actual_assembled_prompt={actual_prompt_tokens} | "
        f"max_completion={max_completion_tokens} | "
        f"total_projected={actual_prompt_tokens + max_completion_tokens}"
    )

    directive = await groq_tpm_scheduler.request_budget(
        estimated_prompt_tokens=actual_prompt_tokens,
        max_completion_tokens=max_completion_tokens,
        preferred_model=preferred_model
    )

    trace = {
        "prompt_tokens": actual_prompt_tokens,
        "completion_tokens": max_completion_tokens,
        "extraction_purpose": strategy,
        "truncation_events": trunc_events
    }

    if not directive.approved:
        return SchemaFreeExtraction(), {}, trace

    try:
        try:
            result, usage = await generate_structured(
                prompt, "groq", directive.model_to_use, max_tokens=max_completion_tokens
            )
        except Exception as e:
            if fallback_model and ("RateLimitError" in str(e) or "429" in str(e)):
                logger.warning(f"RateLimitError encountered with {directive.model_to_use}. Falling back to {fallback_model}.")
                result, usage = await generate_structured(
                    prompt, "groq", fallback_model, max_tokens=max_completion_tokens
                )
            else:
                raise e
        
        if isinstance(result, list):
            result = result[0] if result else {}
            
        # Optional: ensure we have correct keys if model drifts
        result.setdefault("part_1_inventory_scratchpad", "")
        result.setdefault("extracted_fields", {})
        result.setdefault("table_rows", [])
        result.setdefault("footnotes", [])
        result.setdefault("unresolved_items", [])
        
        # Coerce types to prevent Pydantic ValidationErrors on LLM drift
        if not isinstance(result["extracted_fields"], dict):
            result["extracted_fields"] = {"extracted_value": str(result["extracted_fields"])}
        for list_key in ["table_rows", "footnotes", "unresolved_items"]:
            if not isinstance(result[list_key], list):
                result[list_key] = [result[list_key]] if result[list_key] else []
        
        # Inject the drop notice into the actual output object if tables were omitted
        if flattened_tables and len(included_tables) < len(flattened_tables):
            omitted = len(flattened_tables) - len(included_tables)
            result["unresolved_items"].append(f"WARNING: {omitted} table(s) were omitted entirely from extraction due to token budget constraints.")

        result.setdefault("summary", "")

        if not usage.get("prompt_tokens"):
            usage["prompt_tokens"] = actual_prompt_tokens
        if not usage.get("completion_tokens"):
            usage["completion_tokens"] = max_completion_tokens

        trace["prompt_tokens"] = usage["prompt_tokens"]
        trace["completion_tokens"] = usage["completion_tokens"]
        
        # Issue 2 guard: don't pass an empty extraction into merge as valid data
        has_content = (
            bool(result.get("extracted_fields")) or
            bool(result.get("table_rows")) or
            bool(result.get("footnotes"))
        )
        if not has_content:
            logger.warning(f"Batch returned empty extraction (no fields/rows/footnotes). strategy={strategy}")
            return SchemaFreeExtraction(), usage, trace
        
        return SchemaFreeExtraction(**result), usage, trace
    except Exception:
        logger.exception("Extraction failed for schema-free strategy")
        return SchemaFreeExtraction(), {}, trace
