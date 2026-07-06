from typing import Dict, Any, List
from knowledge_service.domain.models.planner import RetrievalPlan
from knowledge_service.domain.models.enums import RetrievalStrategy
from knowledge_service.services.planner.intent_classifier import IntentClassifier
from knowledge_service.services.document_processing.analysis_engine import AnalysisEngine
from knowledge_service.services.document_processing.decision_engine import DecisionEngine

class PlannerRouter:
    """
    Analyzes user query and decides on the retrieval strategy pipeline.
    """
    def __init__(self):
        self.classifier = IntentClassifier()
        self.analysis_engine = AnalysisEngine()
        self.decision_engine = DecisionEngine()
        
    def plan(self, query: str, metadata_filters: Dict[str, Any] = None) -> RetrievalPlan:
        intent = self.classifier.classify(query)
        
        # Analyze query characteristics
        analysis_trace = self.analysis_engine.analyze("", metadata=metadata_filters, query=query)
        
        # Determine retrieval pipeline
        decision_trace = self.decision_engine.decide_retrieval(analysis_trace)
        
        template = "DEFAULT"
        if intent == "SUMMARY":
            template = "SUMMARY"
        elif intent == "TABLE_LOOKUP":
            template = "DATA_EXTRACTION"
            
        return RetrievalPlan(
            intent=intent,
            retrieval_strategy=RetrievalStrategy.HYBRID,
            tool="knowledge_retrieval",
            top_k=decision_trace.top_k,
            metadata_filters={**(metadata_filters or {}), "decision_trace": decision_trace.model_dump()},
            prompt_template=template,
            reranking_enabled=True,
            compression_enabled=False
        )
