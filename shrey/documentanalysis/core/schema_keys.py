# src/core/schema_keys.py
# Single source of truth for all V7State and serialization key names.
# Import this everywhere. Never hardcode these strings in node logic.

class StateKeys:
    RAW_DOCUMENT          = "raw_document"
    STRUCTURE_GRAPH       = "structure_graph"
    LAYOUT_STRUCTURE      = "layout_structure"
    DETERMINISTIC_TAXONOMY = "deterministic_taxonomy"
    CLASSIFICATION        = "classification"
    TABLE_INTELLIGENCE    = "table_intelligence"
    ALLOCATED_SECTIONS    = "allocated_sections"
    SYNTHESIS_MODEL       = "synthesis_model"
    FINANCIAL_EXTRACTIONS = "financial_extractions"
    NARRATIVE_EXTRACTIONS = "narrative_extractions"
    STRUCTURED_DATA       = "structured_data"
    ANOMALIES             = "anomalies"
    CHUNKS                = "chunks"
    TRIPLETS              = "triplets"
    MCS                   = "mcs"
    METRICS               = "metrics"
    SKIP_EXTRACT          = "skip_extract"          # NEW: bypass flag set by routing_node
    TRUNCATION_EVENTS     = "truncation_events"     # NEW: telemetry from budget_node
    EXPLICIT_QUERY        = "explicit_query"        # NEW: user's explicit question or focus
    
    # New keys for the redesigned pipeline
    SCORED_CHUNKS       = "scored_chunks"       # TF-IDF ranked chunks with scores
    ENTITY_MAP          = "entity_map"          # {entity_text: {type, count, chunk_ids[]}}
    TOP_K_CHUNKS        = "top_k_chunks"        # filtered top-k chunks for LLM input
    # TRIPLETS is already defined above, but we will redefine it explicitly for the new architecture
    KNOWLEDGE_GRAPH     = "knowledge_graph"     # {nodes[], edges[], cross_reference_map{}}
    SUMMARY             = "summary"             # {narrative, key_highlights[], main_entities[]}
    RAG_PAYLOAD         = "rag_payload"         # chunks formatted for embedding, sent async

class SerializationKeys:
    # The single canonical key for relationship/KG data across all nodes.
    # generate_mcs(), merge_node, KnowledgeGraphRAG, and the frontend all use this.
    RELATIONSHIP_MAP      = "relationship_map"

    # OrchestratorResponse top-level fields (frontend reads these directly)
    DOCUMENT_TYPE         = "document_type"
    METRICS               = "metrics"
    PROCESSING_STEPS      = "processing_steps"
    MCS                   = "mcs"
    ANOMALIES             = "anomalies"
    CONFIDENCE            = "confidence"
