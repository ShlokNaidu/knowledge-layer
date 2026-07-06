from collections import defaultdict
from core.schema_keys import StateKeys


def kgraph_node(state: dict) -> dict:
    triplets   = state[StateKeys.TRIPLETS]
    entity_map = state[StateKeys.ENTITY_MAP]
    chunks     = state[StateKeys.SCORED_CHUNKS]

    # Build node list from entities
    nodes = []
    for surface, meta in entity_map.items():
        nodes.append({
            "id":           surface,
            "type":         meta["type"],
            "frequency":    meta["count"],
            "chunk_ids":    meta["chunk_ids"],
        })

    # Build edge list from triplets (confidence-filtered)
    edges = []
    for t in triplets:
        if t.get("confidence", 0.0) >= 0.3:
            edges.append({
                "source":     t["subject"],
                "relation":   t["verb"],
                "target":     t["object"],
                "chunk_id":   t["chunk_id"],
                "confidence": t.get("confidence", 0.0),
            })

    # Cross-reference map: entity → list of co-occurring entities in same chunk
    # Build chunk → entities index first
    chunk_entity_index = defaultdict(set)
    for surface, meta in entity_map.items():
        for cid in meta["chunk_ids"]:
            chunk_entity_index[cid].add(surface)

    cross_ref = defaultdict(set)
    for cid, entities in chunk_entity_index.items():
        entities = list(entities)
        for i, e1 in enumerate(entities):
            for e2 in entities[i + 1:]:
                cross_ref[e1].add(e2)
                cross_ref[e2].add(e1)

    knowledge_graph = {
        "nodes":               nodes,
        "edges":               edges,
        "cross_reference_map": {k: list(v) for k, v in cross_ref.items()},
        "node_count":          len(nodes),
        "edge_count":          len(edges),
    }

    state[StateKeys.KNOWLEDGE_GRAPH] = knowledge_graph
    if "metrics" in state:
        state["metrics"].setdefault("steps", []).append({
            "step": "kgraph_node",
            "nodes": len(nodes),
            "edges": len(edges),
            "cross_refs": len(cross_ref),
        })
    return state
