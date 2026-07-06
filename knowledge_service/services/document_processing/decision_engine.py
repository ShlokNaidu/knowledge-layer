import time
from knowledge_service.domain.models.traces import AnalysisTrace, DecisionTrace
from knowledge_service.config.thresholds import threshold_settings

class DecisionEngine:
    """
    Stage 2: Consumes ONLY the AnalysisTrace (no raw text).
    Returns chunking, retrieval, and compression strategy pipelines.
    """
    
    def decide_chunking(self, analysis: AnalysisTrace) -> DecisionTrace:
        start_time = time.perf_counter()
        trace = DecisionTrace()
        
        # Determine chunking pipeline
        if analysis.code_percentage > threshold_settings.high_density_code_threshold:
            trace.chunking_pipeline = ["CODE", "SLIDING_WINDOW"]
            trace.reasoning.append(f"High code density detected ({analysis.code_percentage:.2%}).")
        elif analysis.table_percentage > threshold_settings.high_density_table_threshold:
            trace.chunking_pipeline = ["SLIDING_WINDOW"]
            trace.reasoning.append(f"High table density detected ({analysis.table_percentage:.2%}). Using SLIDING_WINDOW to preserve table layout context.")
        elif analysis.document_structure_probabilities.get("markdown", 0.0) > 0.8:
            if analysis.document_size_bytes > 50000:
                trace.chunking_pipeline = ["MARKDOWN", "SEMANTIC", "ADAPTIVE", "SLIDING_WINDOW"]
                trace.reasoning.append("Large Markdown document detected. Using full semantic adaptive pipeline.")
            else:
                trace.chunking_pipeline = ["MARKDOWN", "SEMANTIC"]
                trace.reasoning.append("Markdown document detected.")
        else:
            if analysis.document_size_bytes > 20000:
                trace.chunking_pipeline = ["SLIDING_WINDOW"]
                trace.reasoning.append("Large unstructured document detected. Using SLIDING_WINDOW to preserve continuous context.")
            else:
                trace.chunking_pipeline = ["RECURSIVE"]
                trace.reasoning.append("Small unstructured document. Using Recursive.")
                
        trace.metrics.latency_ms = (time.perf_counter() - start_time) * 1000
        return trace
        
    def decide_retrieval(self, analysis: AnalysisTrace) -> DecisionTrace:
        start_time = time.perf_counter()
        trace = DecisionTrace()
        
        qc = analysis.query_characteristics or {}
        
        # Base stages
        trace.retrieval_pipeline = ["FILTER"]
        
        # Select retrieval type
        is_question = qc.get("is_question", False)
        length = qc.get("length", 0)
        has_metadata = qc.get("has_metadata_filters", False)
        
        if length <= 3 and not is_question:
            trace.retrieval_pipeline.extend(["SPARSE"])
            trace.reasoning.append("Short keyword-like query. Using SPARSE.")
        elif length > 10 and is_question:
            trace.retrieval_pipeline.extend(["DENSE"])
            trace.reasoning.append("Long natural language question. Using DENSE.")
        else:
            trace.retrieval_pipeline.extend(["SPARSE", "DENSE", "MERGE"])
            trace.reasoning.append("Mixed or ambiguous query. Using HYBRID (Sparse + Dense + Merge).")
            
        trace.retrieval_pipeline.extend(["DEDUP", "THRESHOLD", "CROSS_ENCODER"])
        
        if length > 7:
            trace.compression_strategy = "EXTRACTIVE"
            trace.retrieval_pipeline.extend(["BUDGET", "PROMPT"])
            trace.reasoning.append("Query is complex enough to warrant extractive context compression.")
        else:
            trace.retrieval_pipeline.extend(["BUDGET", "PROMPT"])
            
        # Thresholds
        trace.thresholds_applied = {
            "min_similarity": threshold_settings.min_similarity_score,
            "min_reranker": threshold_settings.min_reranker_score
        }
        
        trace.metrics.latency_ms = (time.perf_counter() - start_time) * 1000
        return trace
