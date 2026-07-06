"""
Inscriptor V7 — Master Execution Graph
Implements the "Structure First, Extract Second" Pipeline.
Optimized for Groq Free Tier.
"""

import logging
import asyncio
import time
from typing import TypedDict, Any, List, Dict

from config import GROQ_MODEL

from langgraph.graph import StateGraph, END
from schemas.output import DocumentAnalysisResult
from schemas.input import DocumentAnalysisRequest
from schemas.document_structure import RawDocument, DocumentStructureGraph
from schemas.table_intelligence import InterpretedTable
from schemas.contracts import SchemaFreeExtraction, DOCUMENT_TYPE_CONTRACTS
from schemas.taxonomy import DocumentClassification
from core.schema_keys import StateKeys

from core.document_structure import parse_raw_document
from core.structure_engine import build_structure_graph
from core.router import route_document
from core.table_engine import build_table_intelligence
from core.financial_resolver import resolve_financials
from core.budget_allocator import allocate_budget, AllocatedSection

from core.taxonomy_engine import TaxonomyEngine
logger = logging.getLogger("inscriptor.v7_graph")

class V7State(TypedDict):
    file_path: str
    llm_model: str
    extraction_model: str
    synthesis_model: str
    document_type_hint: str
    
    raw_document: RawDocument
    structure_graph: DocumentStructureGraph
    
    classification: DocumentClassification
    table_intelligence: List[InterpretedTable]
    
    allocated_sections: List[Any]  # Holds SectionBatch
    financial_extractions: Dict[str, Any]
    narrative_extractions: List[tuple[str, SchemaFreeExtraction]]
    
    final_output: Dict[str, Any]
    anomalies: List[Dict[str, Any]]
    document_summary: str
    metrics: Dict[str, Any]
    
    rag_client: Any
    chunks: List[Any]
    triplets: List[Any]
    deterministic_taxonomy: Dict[str, Any]
    layout_structure: Dict[str, Any]
    skip_extract: bool                         # bypass flag set by routing_node
    truncation_events: List[Dict[str, Any]]    # telemetry from budget/extract
    
    # New redesigned pipeline keys
    scored_chunks: List[Dict[str, Any]]
    entity_map: Dict[str, Any]
    top_k_chunks: List[Dict[str, Any]]
    knowledge_graph: Dict[str, Any]
    summary: Dict[str, Any]
    mcs: Dict[str, Any]
    rag_payload: List[Dict[str, Any]]
    
    metrics: Dict[str, Any]


async def structure_node(state: V7State) -> V7State:
    """Node 1: Physical Parsing and Structure Graph Building"""
    start_time = time.perf_counter()
    logger.info(f"==> Starting Node: structure_node ...")
    
    raw_doc = await parse_raw_document(state["file_path"])
    state["raw_document"] = raw_doc
    state["structure_graph"] = build_structure_graph(raw_doc)
    
    runtime = time.perf_counter() - start_time
    state.setdefault("metrics", {"steps": [], "total_runtime": 0.0, "total_tokens": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}})
    logger.info(f"<== Finished Node: structure in {runtime:.2f}s")
    state["metrics"]["steps"].append({"step": "structure", "runtime": runtime, "tokens": {}})
    state["metrics"]["total_runtime"] += runtime
    return state


async def layout_node(state: V7State) -> V7State:
    """Node 1.5: Layout extraction
    
    Real layout detection is not yet implemented.
    Setting layout_structure to None is intentional and correct.
    Downstream nodes MUST guard: if state["layout_structure"] is not None
    """
    start_time = time.perf_counter()
    logger.info(f"==> Starting Node: layout_node ...")
    
    # Stub disabled — fabricated coordinates are worse than no coordinates.
    # When real layout detection (e.g. LayoutLMv3) is implemented, it replaces this.
    state["layout_structure"] = None
    
    runtime = time.perf_counter() - start_time
    logger.info(f"<== Finished Node: layout in {runtime:.2f}s (stub disabled)")
    state["metrics"]["steps"].append({"step": "layout", "runtime": runtime, "tokens": {}, "status": "skipped_stub_disabled"})
    state["metrics"]["total_runtime"] += runtime
    return state


async def taxonomy_node(state: V7State) -> V7State:
    """Node 1.6: Deterministic Taxonomy Extraction"""
    start_time = time.perf_counter()
    logger.info(f"==> Starting Node: taxonomy_node ...")
    
    taxonomy_engine = TaxonomyEngine()
    raw_text = ""
    if state.get("raw_document"):
        for page in state["raw_document"].pages:
            for block in page.blocks:
                raw_text += block.text + "\n"
                
    metadata = state.get("raw_document").metadata if state.get("raw_document") else {}
    tax = taxonomy_engine.extract_deterministic_fields(raw_text, metadata)
    state["deterministic_taxonomy"] = tax
    
    runtime = time.perf_counter() - start_time
    logger.info(f"<== Finished Node: taxonomy in {runtime:.2f}s")
    state["metrics"]["steps"].append({"step": "taxonomy", "runtime": runtime, "tokens": {}})
    state["metrics"]["total_runtime"] += runtime
    return state


# Document types fully resolved by deterministic nodes.
# These classifications get skip_extract = True.
DETERMINISTIC_SUFFICIENT_TYPES = {
    "annual_report",
    "earnings_report",
    "financial_statement",
    "invoice",
    "purchase_order",
    "bank_statement",
    "tax_document",
}

async def routing_node(state: V7State) -> V7State:
    """Node 2: Deterministic Routing"""
    start_time = time.perf_counter()
    logger.info(f"==> Starting Node: routing_node ...")
    
    # Collect first ~10k chars for routing
    sample_text = ""
    for sec in state["structure_graph"].sections:
        sample_text += sec.title + "\n" + sec.text_content + "\n"
        if len(sample_text) > 15000:
            break
            
    classification = route_document(sample_text, state.get("document_type_hint"))
    state["classification"] = classification
    
    # Set bypass flag: True means extract_node will be skipped entirely
    state["skip_extract"] = classification.document_type in DETERMINISTIC_SUFFICIENT_TYPES
    
    runtime = time.perf_counter() - start_time
    logger.info(f"<== Finished Node: routing in {runtime:.2f}s (skip_extract={state['skip_extract']})")
    state["metrics"]["steps"].append({
        "step": "routing", "runtime": runtime, "tokens": {},
        "classification": classification.document_type,
        "skip_extract": state["skip_extract"],
    })
    state["metrics"]["total_runtime"] += runtime
    return state


async def tables_node(state: V7State) -> V7State:
    """Node 3: Deterministic Table Processing"""
    start_time = time.perf_counter()
    logger.info(f"==> Starting Node: tables_node ...")
    
    tables, _ = await build_table_intelligence(state["raw_document"])
    state["table_intelligence"] = tables
    
    logger.info(f"TABLE_COUNT={len(tables)}")
    for t in tables:
        logger.info(f"TABLE={t.table_id} ROWS={len(t.structured_data)}")
        if t.structured_data:
            logger.info(f"SAMPLE_ROW={list(t.structured_data[0].keys())[:3]}")
    
    runtime = time.perf_counter() - start_time
    logger.info(f"<== Finished Node: tables in {runtime:.2f}s")
    state["metrics"]["steps"].append({"step": "tables", "runtime": runtime, "tokens": {}})
    state["metrics"]["total_runtime"] += runtime
    return state


async def financial_resolver_node(state: V7State) -> V7State:
    """Node 3.5: Financial Resolver"""
    start_time = time.perf_counter()
    logger.info(f"==> Starting Node: financial_resolver_node ...")
    
    # Run deterministic financial table extraction (0 tokens) ONLY for financial reports
    classification = state.get("classification")
    doc_type = classification.document_type if classification else "unknown"
    
    if doc_type in ["annual_report", "earnings_report"]:
        financials = resolve_financials(state["table_intelligence"], state["structure_graph"])
    else:
        financials = {}
        logger.info(f"Skipping financial resolver for doc_type: {doc_type}")
        
    state["financial_extractions"] = financials
    
    logger.info(f"FINANCIAL_RESOLVER_OUTPUT: {financials}")
    
    runtime = time.perf_counter() - start_time
    logger.info(f"<== Finished Node: financial_resolver in {runtime:.2f}s")
    state["metrics"]["steps"].append({"step": "financial_resolver", "runtime": runtime, "tokens": {}})
    state["metrics"]["total_runtime"] += runtime
    return state


async def budget_node(state: V7State) -> V7State:
    """Node 4: Budget Allocator"""
    start_time = time.perf_counter()
    logger.info(f"==> Starting Node: budget_node ...")
    
    from config import ROUTER_MODEL_SMALL, ROUTER_MODEL_LARGE
    
    # Calculate doc tokens
    doc_tokens = sum(len(sec.text_content) // 4 for sec in state["structure_graph"].sections)
    
    # Decouple synthesis from extraction
    state["synthesis_model"] = ROUTER_MODEL_LARGE
    if doc_tokens <= 7998:
        state["extraction_model"] = ROUTER_MODEL_SMALL
    else:
        state["extraction_model"] = ROUTER_MODEL_LARGE
    # The semantic chunking is now fully handled in chunk_node.
    # Legacy extraction batching logic removed.
    
    runtime = time.perf_counter() - start_time
    logger.info(f"<== Finished Node: budget in {runtime:.2f}s")
    state["metrics"]["steps"].append({"step": "budget", "runtime": runtime, "tokens": {}})
    state["metrics"]["total_runtime"] += runtime
    return state





async def validate_node(state: V7State) -> V7State:
    """Node 7: Final Validation"""
    start_time = time.perf_counter()
    logger.info(f"==> Starting Node: validate_node ...")
    taxonomy = state.get("deterministic_taxonomy", {})
    financials = state.get("financial_extractions", {})
    
    # Combine financials with taxonomy
    extracted_data = dict(taxonomy)
    for k, v in financials.items():
        extracted_data[k] = v.get("value") if isinstance(v, dict) else v
        
    logger.info(f"VALIDATE_INPUT_STRUCTURED: {extracted_data}")
    
    from validators.date_validator import validate_dates
    from validators.math_validator import validate_math
    from validators.gst_validator import validate_gst
    from validators.contract_validator import validate_contract
    from validators.bank_validator import validate_bank_statement
    from validators.field_validator import validate_fields

    doc_type = state.get("classification").document_type if state.get("classification") else "unknown"

    anomalies = validate_dates(extracted_data)
    
    if doc_type in ["invoice", "purchase_order", "receipt", "annual_report", "earnings_report", "bank_statement"]:
        line_items = extracted_data.get("line_items", [])
        if not isinstance(line_items, list):
            line_items = []
        stated_totals = {
            "subtotal": extracted_data.get("subtotal"),
            "grand_total": extracted_data.get("grand_total"),
            "adjustments": extracted_data.get("adjustments", []),
        }
        anomalies.extend(validate_math(line_items, stated_totals))
        
    if doc_type in ["invoice", "purchase_order", "receipt"]:
        is_ocr = state.get("raw_document") and state["raw_document"].metadata.get("source") == "ocr_adapter"
        
        raw_text = ""
        if state.get("raw_document"):
            for page in state["raw_document"].pages:
                for block in page.blocks:
                    raw_text += block.text + "\n"
                    
        anomalies.extend(validate_gst(extracted_data, is_ocr=bool(is_ocr), raw_text=raw_text))
        
    if doc_type == "contract":
        anomalies.extend(validate_contract(extracted_data))
        
    if doc_type == "bank_statement":
        anomalies.extend(validate_bank_statement(extracted_data))

    field_anomalies, _ = validate_fields(doc_type, extracted_data)
    anomalies.extend(field_anomalies)
    
    from core.quality_engine import QualityEngine
    qe = QualityEngine()
    
    # Pass document_type so QualityEngine checks the correct mandatory fields
    quality_metrics = qe.calculate_quality_metrics(
        state.get("deterministic_taxonomy", {}),
        document_type=doc_type
    )
    
    # Convert quality engine missing fields to anomalies
    for missing in quality_metrics.get("integrity", {}).get("missing_mandatory_fields", []):
        from schemas.output import Anomaly
        anomalies.append(Anomaly(
            field=missing,
            severity="warning",
            anomaly_source="validation_error",
            description="Mandatory field missing after deterministic extraction."
        ))

    state["anomalies"] = [a.model_dump() if hasattr(a, 'model_dump') else a for a in anomalies]
    
    logger.info(f"VALIDATE_OUTPUT_STRUCTURED: {extracted_data}")
    
    runtime = time.perf_counter() - start_time
    logger.info(f"<== Finished Node: validate in {runtime:.2f}s")
    state["metrics"]["steps"].append({"step": "validate", "runtime": runtime, "tokens": {}})
    state["metrics"]["total_runtime"] += runtime
    return state




def build_graph() -> StateGraph:
    """Build the V7 Main Orchestrator Graph."""
    workflow = StateGraph(V7State)

    from graphs.nodes.chunk_node import chunk_node
    from graphs.nodes.signal_node import signal_node
    from graphs.nodes.triplet_node import triplet_node
    from graphs.nodes.kgraph_node import kgraph_node
    from graphs.nodes.summarize_node import summarize_node
    from graphs.nodes.merge_node import merge_node

    workflow.add_node("structure", structure_node)
    workflow.add_node("layout", layout_node)
    workflow.add_node("taxonomy", taxonomy_node)
    workflow.add_node("routing", routing_node)
    workflow.add_node("tables", tables_node)
    workflow.add_node("financial_resolver", financial_resolver_node)
    workflow.add_node("budget", budget_node)
    workflow.add_node("chunk_node", chunk_node)
    workflow.add_node("signal_node", signal_node)
    workflow.add_node("triplet_node", triplet_node)
    workflow.add_node("kgraph_node", kgraph_node)
    workflow.add_node("summarize_node", summarize_node)
    workflow.add_node("merge_node", merge_node)
    workflow.add_node("validate", validate_node)

    workflow.set_entry_point("structure")
    workflow.add_edge("structure", "layout")
    workflow.add_edge("layout", "taxonomy")
    workflow.add_edge("taxonomy", "routing")
    workflow.add_edge("routing", "tables")
    workflow.add_edge("tables", "financial_resolver")
    workflow.add_edge("financial_resolver", "budget")
    workflow.add_edge("budget", "chunk_node")
    workflow.add_edge("chunk_node", "signal_node")
    workflow.add_edge("signal_node", "triplet_node")
    workflow.add_edge("triplet_node", "kgraph_node")
    workflow.add_edge("kgraph_node", "summarize_node")
    workflow.add_edge("summarize_node", "merge_node")
    workflow.add_edge("merge_node", "validate")
    workflow.add_edge("validate", END)

    return workflow.compile()




class DocumentAnalysisAgent:
    """Inscriptor V7 — Document Analysis Agent wrapper."""

    def __init__(self):
        self.workflow = build_graph()

    async def run(self, request: DocumentAnalysisRequest, rag_client=None) -> DocumentAnalysisResult:
        """Run the V7 document intelligence pipeline."""
        initial_state = {
            "file_path": request.file_path,
            "llm_model": request.llm_model or GROQ_MODEL,
            "document_type_hint": request.document_type,
            StateKeys.EXPLICIT_QUERY: getattr(request, "explicit_query", None),
            "rag_client": rag_client
        }

        result_state = await self.workflow.ainvoke(initial_state)

        # Map to old frontend result shape if needed, using safe gets
        metrics = result_state.get("metrics", {})
        processing_steps = []
        for s in metrics.get("steps", []):
            t = s.get('tokens', {})
            rt = s.get('runtime', 0.0)
            processing_steps.append(f"{s.get('step', 'unknown')}] {rt:.2f}s | {t.get('total_tokens', 0)} tokens")
        processing_steps.append(f"Total Runtime: {metrics.get('total_runtime', 0):.2f}s | Total Tokens: {metrics.get('total_tokens', {}).get('total_tokens', 0)}")

        classification = result_state.get("classification")
        final_output = result_state.get("final_output", {})
        
        # Calculate Completeness
        contract_class = DOCUMENT_TYPE_CONTRACTS.get(classification.document_type if classification else "")
        schema = contract_class() if contract_class else None
        
        extracted_data = final_output.get("structured_data", {})
        
        all_required = []
        if schema:
            all_required.extend(schema.required_fields)
            if hasattr(schema, "financial_fields"):
                all_required.extend(schema.financial_fields)
                
        if all_required:
            filled = sum(1 for k in all_required if k in extracted_data and extracted_data[k] is not None)
            completeness_score = filled / len(all_required)
        else:
            completeness_score = 1.0 if extracted_data else 0.0
            
        coverage_score = 1.0 if len(extracted_data) > 0 else 0.0
        
        routing_conf = classification.confidence if classification else 0.0
        overall_conf = (routing_conf + completeness_score) / 2.0
        
        anomalies = result_state.get("anomalies", [])
        
        # Apply anomaly-aware confidence multiplicative scaling
        multiplier = 1.0
        for anomaly in anomalies:
            severity = anomaly.get("severity", "warning")
            if severity == "critical":
                multiplier *= 0.90
            elif severity == "warning":
                multiplier *= 0.95
                
        overall_conf = overall_conf * multiplier
        
        res = DocumentAnalysisResult(
            document_category=classification.domain if classification else "Unknown",
            document_type=classification.document_type if classification else "Unknown",
            extraction_strategy=classification.strategy if classification else "NarrativeSynthesis",
            metadata=result_state.get("raw_document").metadata if result_state.get("raw_document") else {},
            completeness={"average_score": completeness_score},
            confidence={"overall": overall_conf},
            low_confidence_sections=[],
            structured_data=extracted_data,
            discovered_insights=final_output.get("discovered_insights", []),
            entity_memory=final_output.get("extracted_entities", []),
            conflicts=[],
            raw_tables=final_output.get("tables", []),
            anomalies=result_state.get("anomalies", []),
            document_summary=result_state.get("document_summary", "Summary unavailable."),
            processing_steps=processing_steps,
            metrics=metrics,
            mcs=result_state.get("mcs", {}),
            rag_payload=result_state.get("rag_payload", [])
        )
        return res
