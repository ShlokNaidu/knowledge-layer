"""
Inscriptor V7 — Deterministic Merge Engine

Replaces LLM Aggregators. Merges deterministic numerical data from tables
and targeted narrative data from the LLM via strict dictionary updates and set hashing.
"""

import json
import logging
from typing import List, Dict, Any, Tuple
from schemas.contracts import SchemaFreeExtraction
from schemas.table_intelligence import InterpretedTable
from core.flatten_tables import flatten_raw_table, render_for_prompt

logger = logging.getLogger("inscriptor.merge_engine")


def _row_signature(row: Any) -> str:
    """
    Compute a stable content-hash for a table row (dict or other) so we can
    deduplicate rows that appear identically across multiple extraction chunks.
    """
    try:
        if isinstance(row, dict):
            # Exclude structural metadata keys that the LLM or pipeline might vary
            clean_row = {k: v for k, v in row.items() if k not in ("table_id", "row", "row_id")}
            return json.dumps(clean_row, sort_keys=True, default=str)
        return json.dumps(row, sort_keys=True, default=str)
    except (TypeError, ValueError):
        return str(row)


def merge_extractions(
    narrative_extractions: List[Tuple[str, SchemaFreeExtraction]],
    tables: List[InterpretedTable]
) -> Tuple[Dict[str, Any], List[Dict]]:
    """
    Merge all sources deterministically into a single JSON schema.
    Returns (final_output, traces)
    """
    logger.info(f"Merging {len(narrative_extractions)} narrative outputs and {len(tables)} tables.")
    
    final_output = {
        "structured_data": {},
        "discovered_insights": [],
        "extracted_entities": [],
        "tables": [],
        "footnotes": [],
        "unresolved_items": [],
        "summaries": []
    }
    
    traces = []
    
    # Track seen row signatures to avoid duplicates
    seen_row_sigs = set()
    
    # 1. Merge Narrative Extractions
    # First-value wins for scalars. Lists are merged and deduplicated.
    for section_name, ext in narrative_extractions:
        # Merge structured data from schema-free extracted_fields
        for k, v in ext.extracted_fields.items():
            if v is None:
                continue
                
            if k not in final_output["structured_data"] or final_output["structured_data"][k] is None:
                final_output["structured_data"][k] = v
                traces.append({
                    "field_name": k,
                    "value": v,
                    "source_method": "llm_targeted_extraction",
                    "source_location": section_name,
                    "confidence": 0.95,
                    "merge_action": "insert"
                })
            else:
                # Resolve conflict to avoid silent merge losses
                existing_v = final_output["structured_data"][k]
                if isinstance(existing_v, str) and isinstance(v, str):
                    if v not in existing_v:
                        final_output["structured_data"][k] = existing_v + "\n" + v
                    decision = "concatenated"
                elif isinstance(existing_v, list) and isinstance(v, list):
                    final_output["structured_data"][k] = existing_v + [x for x in v if x not in existing_v]
                    decision = "extended"
                elif isinstance(existing_v, dict) and isinstance(v, dict):
                    existing_v.update(v)
                    decision = "updated_dict"
                else:
                    final_output["structured_data"][k] = str(existing_v) + " | " + str(v)
                    decision = "appended_stringified"
                    
                traces.append({
                    "field_name": k,
                    "value": final_output["structured_data"][k],
                    "source_method": "llm_targeted_extraction_conflict",
                    "source_location": section_name,
                    "confidence": 0.80,
                    "merge_action": decision
                })
                
        # Merge table_rows with deduplication
        if ext.table_rows:
            if "line_items" not in final_output["structured_data"]:
                final_output["structured_data"]["line_items"] = []
            for row in ext.table_rows:
                sig = _row_signature(row)
                if sig not in seen_row_sigs:
                    seen_row_sigs.add(sig)
                    final_output["structured_data"]["line_items"].append(row)

        # Merge footnotes with deduplication
        if ext.footnotes:
            for fn in ext.footnotes:
                sig = _row_signature(fn)
                if sig not in seen_row_sigs:
                    seen_row_sigs.add(sig)
                    final_output["footnotes"].append(fn)
        if ext.unresolved_items:
            final_output["unresolved_items"].extend(ext.unresolved_items)
        if ext.summary:
            final_output["summaries"].append(ext.summary)
    
    # 2. Merge Table Data (Deterministic)
    # Only merge deterministic table rows if the LLM did NOT already extract
    # table_rows for this document. If the LLM already has line_items, the
    # deterministic data would just be noisy duplicates with col_N keys.
    llm_has_line_items = bool(final_output["structured_data"].get("line_items"))
    
    for table in tables:
        if table.structured_data:
            if table.table_type == "Transactional" and not llm_has_line_items:
                # Only use deterministic table data as a fallback
                if "line_items" not in final_output["structured_data"]:
                    final_output["structured_data"]["line_items"] = []
                    
                for row in table.structured_data:
                    sig = _row_signature(row)
                    if sig not in seen_row_sigs:
                        seen_row_sigs.add(sig)
                        final_output["structured_data"]["line_items"].append(row)
                
                traces.append({
                    "field_name": "line_items",
                    "value": f"[{len(table.structured_data)} rows from {table.table_id}]",
                    "source_method": "deterministic_table_fallback",
                    "source_location": table.table_id,
                    "confidence": 1.0,
                    "merge_action": "fallback_insert"
                })
                
            # Flatten and render to markdown for downstream orchestrator consumption
            flat_table = flatten_raw_table({"table_id": table.table_id, "type": table.table_type, "data": table.structured_data})
            markdown_str = render_for_prompt([flat_table])
            
            final_output["tables"].append({
                "table_id": table.table_id,
                "type": table.table_type,
                "data": table.structured_data,
                "markdown_data": markdown_str
            })
            
    return final_output, traces
