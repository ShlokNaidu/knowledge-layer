from core.schema_keys import StateKeys

import logging
logger = logging.getLogger("inscriptor.v7_graph")

def merge_node(state: dict) -> dict:
    logger.info("==> Starting Node: merge_node ...")
    kg         = state[StateKeys.KNOWLEDGE_GRAPH]
    top_chunks = state[StateKeys.TOP_K_CHUNKS]
    summary    = state[StateKeys.SUMMARY]
    taxonomy   = state.get(StateKeys.DETERMINISTIC_TAXONOMY, {})
    financial  = state.get(StateKeys.FINANCIAL_EXTRACTIONS, {})
    anomalies  = state.get(StateKeys.ANOMALIES, [])
    trunc      = state.get(StateKeys.TRUNCATION_EVENTS, [])
    metrics    = state.get(StateKeys.METRICS, {})
    
    logger.info("merge_node: Assembling MCS...")
    mcs = {
        # Branch 1 — Knowledge graph
        "kg_branch": {
            "entities":             kg["nodes"],
            "relations":            kg["edges"],
            "cross_reference_map":  kg["cross_reference_map"],
            "node_count":           kg.get("node_count", 0),
            "edge_count":           kg.get("edge_count", 0),
        },

        # Branch 2 — Chunk store (section-ordered, with full metadata)
        "chunk_branch": {
            "top_k_chunks": [
                {
                    "chunk_id":       c["chunk_id"],
                    "text":           c["text"],
                    "section_header": c["section_header"],
                    "section_depth":  c["section_depth"],
                    "page_number":    c["page_number"],
                    "tfidf_score":    c["tfidf_score"],
                    "source_type":    c["source_type"],
                }
                for c in top_chunks
            ],
            "section_order": _extract_section_order(top_chunks),
            "header_metadata": _build_header_metadata(top_chunks),
        },

        # Branch 3 — LLM summary output
        "summary_branch": {
            "narrative_summary": summary.get("narrative_summary", ""),
            "top_5_topics":      summary.get("top_5_topics", []),
            "main_entities":     summary.get("main_entities", []),
            "explicit_answer":   summary.get("explicit_answer", ""),
        },

        # Deterministic extractions (financial resolver output + taxonomy)
        "deterministic_branch": {
            "taxonomy":   taxonomy,
            "financials": financial,
        },

        # Pipeline health metadata
        "pipeline_meta": {
            "anomalies":          anomalies,
            "truncation_events":  trunc,
            "processing_metrics": metrics,
            "llm_calls_made":     1,   # always exactly 1
        },
    }

    state[StateKeys.MCS] = mcs

    # Build RAG payload — ALL chunks with full metadata (not just top-k)
    # This goes to the async embedding store, not the API response
    all_chunks = state[StateKeys.SCORED_CHUNKS]
    state[StateKeys.RAG_PAYLOAD] = [
        {
            "chunk_id":       c["chunk_id"],
            "text":           c["text"],
            "section_header": c["section_header"],
            "section_depth":  c["section_depth"],
            "page_number":    c["page_number"],
            "source_type":    c["source_type"],
            "embedding_text": _build_embedding_text(c),   # enriched text for embedding
        }
        for c in all_chunks
    ]

    if "metrics" in state:
        state["metrics"].setdefault("steps", []).append({"step": "merge_node", "mcs_assembled": True})
    return state


def _extract_section_order(chunks: list) -> list:
    """Return unique section headers in document order (preserving first appearance)."""
    seen, order = set(), []
    for c in sorted(chunks, key=lambda x: x.get("char_offset", 0)):
        h = c.get("section_header", "")
        if h and h not in seen:
            seen.add(h)
            order.append(h)
    return order


def _build_header_metadata(chunks: list) -> dict:
    """Map each section header to its depth and page number."""
    meta = {}
    for c in chunks:
        h = c.get("section_header", "")
        if h and h not in meta:
            meta[h] = {
                "depth":       c.get("section_depth", 1),
                "page_number": c.get("page_number"),
            }
    return meta


def _build_embedding_text(chunk: dict) -> str:
    """
    Prepend the section header and page context to the chunk text before embedding.
    This makes retrieval context-aware — the header travels with the chunk
    into the vector store so similarity search can distinguish same text in
    different sections.
    """
    header = chunk.get("section_header", "")
    page   = chunk.get("page_number")
    prefix = ""
    if header:
        prefix += f"[Section: {header}]"
    if page:
        prefix += f" [Page: {page}]"
    return f"{prefix}\n{chunk['text']}".strip()
