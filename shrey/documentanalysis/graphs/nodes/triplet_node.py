import re
from core.schema_keys import StateKeys

TOP_K_FOR_TRIPLETS = 30   # process only the highest-signal chunks


def triplet_node(state: dict) -> dict:
    scored_chunks = state[StateKeys.SCORED_CHUNKS]
    entity_map    = state[StateKeys.ENTITY_MAP]

    # Only process top-k chunks — low-score chunks rarely yield useful triplets
    top_k = scored_chunks[:TOP_K_FOR_TRIPLETS]
    state[StateKeys.TOP_K_CHUNKS] = top_k   # store for LLM input in summarize_node

    triplets = []
    for chunk in top_k:
        chunk_triplets = _extract_triplets(chunk["text"], chunk["chunk_id"])
        triplets.extend(chunk_triplets)

    # Score triplets: higher if both subject and object are known entities
    known_entities = set(entity_map.keys())
    for t in triplets:
        subject_known = any(e in t["subject"] for e in known_entities)
        object_known  = any(e in t["object"]  for e in known_entities)
        t["confidence"] = 1.0 if (subject_known and object_known) \
                         else 0.6 if (subject_known or object_known) \
                         else 0.3

    # Sort by confidence, deduplicate by (subject, verb, object) key
    seen = set()
    deduped = []
    for t in sorted(triplets, key=lambda x: x["confidence"], reverse=True):
        key = (t["subject"].lower(), t["verb"].lower(), t["object"].lower())
        if key not in seen:
            seen.add(key)
            deduped.append(t)

    state[StateKeys.TRIPLETS] = deduped
    if "metrics" in state:
        state["metrics"].setdefault("steps", []).append({
            "step": "triplet_node",
            "top_k_chunks_used": len(top_k),
            "triplets_extracted": len(deduped),
        })
    return state


def _extract_triplets(text: str, chunk_id: str) -> list:
    """
    Extract SVO triplets. Uses spaCy if the model is loaded, regex patterns otherwise.
    """
    try:
        from core.chunking_engine import _nlp   # the graceful-fallback import from Phase 1
    except ImportError:
        _nlp = None

    if _nlp is not None:
        return _spacy_triplets(text, chunk_id, _nlp)
    return _regex_triplets(text, chunk_id)


def _spacy_triplets(text: str, chunk_id: str, nlp) -> list:
    triplets = []
    doc = nlp(text[:5000])   # cap to avoid memory spikes on large chunks
    for sent in doc.sents:
        subj = [t for t in sent if t.dep_ in ("nsubj", "nsubjpass")]
        obj  = [t for t in sent if t.dep_ in ("dobj", "pobj", "attr")]
        verb = [t for t in sent if t.pos_ == "VERB"]
        if subj and verb and obj:
            triplets.append({
                "subject":  subj[0].text,
                "verb":     verb[0].lemma_,
                "object":   obj[0].text,
                "chunk_id": chunk_id,
                "confidence": 0.0,   # scored in triplet_node after entity check
            })
    return triplets


def _regex_triplets(text: str, chunk_id: str) -> list:
    """
    Fallback: extract simple NP-VP-NP patterns using regex.
    Less precise than spaCy but zero dependency.
    """
    # Pattern: a capitalized noun phrase, a verb, another noun phrase
    SVO_PATTERN = re.compile(
        r'([A-Z][a-zA-Z\s]{2,30}?)\s+((?:is|are|was|were|has|have|had|'
        r'reported|recorded|shows?|indicates?|reveals?|increased?|decreased?|'
        r'acquired?|owns?|controls?|manages?|provides?|supplies?)\w*)\s+'
        r'([a-zA-Z][a-zA-Z\s\d,\.]{2,40}?)(?:[,\.]|$)'
    )
    triplets = []
    for sent in re.split(r'[.!?]\s+', text):
        for m in SVO_PATTERN.finditer(sent):
            triplets.append({
                "subject":  m.group(1).strip(),
                "verb":     m.group(2).strip(),
                "object":   m.group(3).strip(),
                "chunk_id": chunk_id,
                "confidence": 0.0,
            })
    return triplets
