from core.schema_keys import StateKeys
import logging
import llm_provider

logger = logging.getLogger("inscriptor.summarize_node")

TOP_K_FOR_LLM   = 7     # max chunks sent to LLM
MAX_ENTITY_HINT = 30    # max entities listed in prompt as "already known"
MAX_PROMPT_CHARS = 12000


async def summarize_node(state: dict) -> dict:
    top_k_chunks  = state[StateKeys.TOP_K_CHUNKS]
    kg            = state[StateKeys.KNOWLEDGE_GRAPH]
    taxonomy      = state.get(StateKeys.DETERMINISTIC_TAXONOMY, {})
    financial     = state.get(StateKeys.FINANCIAL_EXTRACTIONS, {})
    classification = state.get(StateKeys.CLASSIFICATION)
    doc_type = getattr(classification, "document_type", "unknown") if classification else "unknown"

    explicit_query = state.get(StateKeys.EXPLICIT_QUERY)

    # If the user asked a specific query, re-rank the top chunks to prioritize chunks containing query terms
    if explicit_query:
        import re
        # Basic keyword overlap scoring
        query_words = set(re.findall(r'\w+', explicit_query.lower()))
        query_words = {w for w in query_words if len(w) > 3} # ignore very short words
        
        def score_for_query(chunk):
            text_lower = chunk["text"].lower()
            overlap = sum(1 for w in query_words if w in text_lower)
            return chunk["tfidf_score"] + (overlap * 2.0) # boost chunks with query words
            
        ranked_chunks = sorted(top_k_chunks, key=score_for_query, reverse=True)
        llm_chunks = ranked_chunks[:TOP_K_FOR_LLM]
    else:
        # Otherwise, just use the global TF-IDF ranked chunks
        llm_chunks = top_k_chunks[:TOP_K_FOR_LLM]

    # Top entities by frequency for the hint block
    top_entities = sorted(
        kg["nodes"], key=lambda n: n.get("frequency", 0), reverse=True
    )[:MAX_ENTITY_HINT]

    # Build the payload without the task instructions first
    payload = _build_summary_payload(
        chunks        = llm_chunks,
        top_entities  = top_entities,
        taxonomy      = taxonomy,
        financial     = financial,
        doc_type      = doc_type,
    )

    # Semantic truncation — never hard-slice
    from core.extraction_router import semantic_truncate
    payload, trunc_events = semantic_truncate(payload, MAX_PROMPT_CHARS)
    if trunc_events:
        existing = state.get(StateKeys.TRUNCATION_EVENTS, [])
        state[StateKeys.TRUNCATION_EVENTS] = existing + trunc_events
        
    explicit_query = state.get(StateKeys.EXPLICIT_QUERY)
    prompt = payload + "\n\n" + _build_summary_instructions(explicit_query)

    raw_response, usage = await llm_provider.generate_text(
        prompt         = prompt,
        provider       = "groq",
        model          = state.get(StateKeys.SYNTHESIS_MODEL, "llama-3.3-70b-versatile"),
        max_tokens     = 1500,
    )

    logger.info(
        "LLM_USAGE | prompt_tokens=%d | completion_tokens=%d | total_tokens=%d",
        usage.get("prompt_tokens", 0),
        usage.get("completion_tokens", 0),
        usage.get("total_tokens", 0),
    )

    summary = _parse_summary_response(raw_response)
    state[StateKeys.SUMMARY] = summary
    if "metrics" in state:
        state["metrics"].setdefault("steps", []).append({
            "step": "summarize_node",
            "llm_call": True,
            "chunks_sent": len(llm_chunks),
            "entities_hinted": len(top_entities),
            "truncation_events": len(trunc_events),
            "prompt_tokens": usage.get("prompt_tokens", 0),
            "completion_tokens": usage.get("completion_tokens", 0),
            "total_tokens": usage.get("total_tokens", 0),
        })
    return state


def _build_summary_payload(chunks, top_entities, taxonomy, financial, doc_type) -> str:
    lines = []

    lines.append(f"Document type: {doc_type}")
    lines.append("")

    # Tell the LLM what is already resolved — do not re-derive these
    lines.append("## Already resolved deterministically (do not re-extract):")
    for k, v in taxonomy.items():
        if v:
            lines.append(f"  {k}: {v}")
    if financial:
        lines.append("  Financial figures already extracted:")
        for k, v in list(financial.items())[:10]:
            lines.append(f"    {k}: {v}")

    lines.append("")
    lines.append("## Known entities (already identified — confirm or refine only):")
    for e in top_entities:
        lines.append(f"  [{e.get('type')}] {e.get('id')} (appears {e.get('frequency')}x)")

    lines.append("")
    lines.append("## Most informative document sections:")
    for i, chunk in enumerate(chunks):
        header = chunk.get("section_header", "")
        page   = chunk.get("page_number")
        loc    = f"§ {header}" + (f" (p.{page})" if page else "")
        lines.append(f"\n--- {loc} ---")
        lines.append(chunk.get("text", ""))

    return "\n".join(lines)

def _build_summary_instructions(explicit_query: str = None) -> str:
    lines = []
    
    if explicit_query:
        lines.append("## Explicit User Query:")
        lines.append(f'The user specifically asked: "{explicit_query}"')
        lines.append("You MUST prioritize answering this query in the `explicit_answer` field based on the document text.")
        lines.append("IMPORTANT FORMATTING RULE: If your answer involves a list of items with multiple attributes, structured data, or comparisons, you MUST automatically format your answer as a Markdown table within the string, even if the user didn't explicitly ask for one.")
        lines.append("")
        
    lines.append("## Task:")
    lines.append("Return ONLY valid JSON with this exact structure — no preamble, no markdown fences:")
    lines.append("""{
  "narrative_summary": "3-5 sentence plain-language summary of the document",
  "top_5_topics": [
    {"topic": "Name of topic 1", "gist": "1-2 sentence gist of this topic"},
    {"topic": "Name of topic 2", "gist": "1-2 sentence gist of this topic"}
  ],
  "main_entities": [
    {"name": "entity name", "type": "ENTITY_TYPE", "significance": "one line why this entity matters"}
  ],
  "explicit_answer": "If the user provided a question or instruction, answer it here. Otherwise, leave empty."
}""")
    lines.append("top_5_topics must be the 5 most critical themes or subjects in the document.")
    lines.append("main_entities: include the 5-8 most significant entities only.")

    return "\n".join(lines)


def _parse_summary_response(raw: str) -> dict:
    import json, re
    raw = str(raw).strip()
    # Strip markdown fences if the model added them despite instructions
    raw = re.sub(r'^```(?:json)?\s*', '', raw, flags=re.MULTILINE)
    raw = re.sub(r'\s*```$', '', raw, flags=re.MULTILINE)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Graceful fallback — never crash the pipeline on LLM format failure
        return {
            "narrative_summary": raw[:500],
            "top_5_topics":      [],
            "main_entities":     [],
            "explicit_answer":   "",
            "_parse_error":      True,
        }
