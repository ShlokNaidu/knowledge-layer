import math
import re
from collections import defaultdict, Counter
from core.schema_keys import StateKeys

# Entity pattern registry — extend per document classification as needed
ENTITY_PATTERNS = {
    "MONEY":    r'\b(?:USD|INR|GBP|EUR|₹|\$|£|€)\s?[\d,]+(?:\.\d+)?(?:\s?(?:million|billion|crore|lakh|k))?\b',
    "DATE":     r'\b(?:\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|\d{4}[-/]\d{2}[-/]\d{2}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s\d{1,2},?\s\d{4})\b',
    "PERCENT":  r'\b\d+(?:\.\d+)?%\b',
    "ORG":      r'\b[A-Z][a-zA-Z]+(?:\s[A-Z][a-zA-Z]+){0,3}(?:\s(?:Ltd|LLC|Inc|Corp|Pvt|Plc|LLP|GmbH)\.?)?\b',
    "GSTIN":    r'\b\d{2}[A-Z]{5}\d{4}[A-Z]{1}[A-Z\d]{1}[Z]{1}[A-Z\d]{1}\b',
    "PAN":      r'\b[A-Z]{5}\d{4}[A-Z]\b',
    "QUANTITY": r'\b\d+(?:,\d{3})*(?:\.\d+)?\s?(?:units?|pcs?|kg|g|tons?|liters?|ltrs?|sqft|acres?)\b',
}


def signal_node(state: dict) -> dict:
    chunks   = state[StateKeys.SCORED_CHUNKS]
    tables   = state.get(StateKeys.TABLE_INTELLIGENCE, {})
    taxonomy = state.get(StateKeys.DETERMINISTIC_TAXONOMY, {})

    # --- TF-IDF scoring ---
    corpus = [c["text"] for c in chunks]
    tf_idf_scores = _compute_tfidf(corpus)

    # Attach scores to chunks
    scored = []
    for i, chunk in enumerate(chunks):
        chunk = dict(chunk)
        chunk["tfidf_score"] = tf_idf_scores[i]
        scored.append(chunk)

    # Sort by score descending for later top-k selection
    scored.sort(key=lambda c: c["tfidf_score"], reverse=True)
    state[StateKeys.SCORED_CHUNKS] = scored

    # --- Entity extraction over merged input ---
    # Merge: all chunk text + serialized table values + taxonomy string values
    merged_text = " ".join(c["text"] for c in chunks)
    merged_text += " " + _flatten_tables(tables)
    merged_text += " " + _flatten_taxonomy(taxonomy)

    entity_map = defaultdict(lambda: {"type": None, "count": 0, "chunk_ids": []})

    for entity_type, pattern in ENTITY_PATTERNS.items():
        for match in re.finditer(pattern, merged_text):
            surface = match.group(0).strip()
            entity_map[surface]["type"]  = entity_type
            entity_map[surface]["count"] += 1

    # Tag which chunks each entity appears in
    for chunk in chunks:
        for entity_type, pattern in ENTITY_PATTERNS.items():
            for match in re.finditer(pattern, chunk["text"]):
                surface = match.group(0).strip()
                if chunk["chunk_id"] not in entity_map[surface]["chunk_ids"]:
                    entity_map[surface]["chunk_ids"].append(chunk["chunk_id"])

    state[StateKeys.ENTITY_MAP] = dict(entity_map)
    
    if "metrics" in state:
        state["metrics"].setdefault("steps", []).append({
            "step": "signal_node",
            "total_chunks_scored": len(scored),
            "total_entities_found": len(entity_map),
        })
        
    return state


def _compute_tfidf(corpus: list) -> list:
    """Compute a single TF-IDF score per document (chunk) representing its
    informativeness relative to the corpus."""
    if not corpus:
        return []

    tokenized = [_tokenize(doc) for doc in corpus]
    N = len(tokenized)

    # IDF: log(N / (1 + df)) for each term
    df = Counter()
    for tokens in tokenized:
        for term in set(tokens):
            df[term] += 1
    idf = {term: math.log(N / (1 + df[term])) for term in df}

    scores = []
    for tokens in tokenized:
        if not tokens:
            scores.append(0.0)
            continue
        tf = Counter(tokens)
        total = len(tokens)
        score = sum((tf[t] / total) * idf.get(t, 0) for t in tf)
        scores.append(round(score, 6))
    return scores


def _tokenize(text: str) -> list:
    """Lowercase, strip punctuation, remove stopwords."""
    STOPWORDS = {
        "the","a","an","and","or","but","in","on","at","to","for","of","with",
        "is","are","was","were","be","been","has","have","had","it","its","this",
        "that","these","those","by","from","as","not","no","so","if","then",
    }
    tokens = re.findall(r'\b[a-z]{3,}\b', text.lower())
    return [t for t in tokens if t not in STOPWORDS]


def _flatten_tables(tables) -> str:
    parts = []
    if isinstance(tables, list):
        for tbl in tables:
            rows = getattr(tbl, "structured_data", [])
            for row in rows:
                if isinstance(row, dict):
                    parts.append(" ".join(str(v) for v in row.values()))
                elif isinstance(row, list):
                    parts.append(" ".join(str(v) for v in row))
    else:
        for tbl in tables.values():
            for row in tbl.get("rows", []):
                if isinstance(row, dict):
                    parts.append(" ".join(str(v) for v in row.values()))
                elif isinstance(row, list):
                    parts.append(" ".join(str(v) for v in row))
    return " ".join(parts)


def _flatten_taxonomy(taxonomy: dict) -> str:
    return " ".join(str(v) for v in taxonomy.values() if isinstance(v, (str, int, float)))
