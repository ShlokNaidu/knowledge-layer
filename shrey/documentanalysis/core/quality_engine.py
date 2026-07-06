"""
Inscriptor - Quality Engine

Centralizes validation, conflict detection, and confidence scoring across engines.
"""

from typing import Dict, Any, List


class QualityEngine:
    """Centralizes quality assessment across the pipeline.
    
    Called from validate_node with the deterministic_taxonomy dict.
    Must NOT depend on fields that only exist after LLM extraction.
    """

    # Fields that should be populated by deterministic extraction for common doc types
    MANDATORY_TAXONOMY_FIELDS = {
        "invoice": ["invoice_number", "date", "vendor_gstin"],
        "purchase_order": ["po_number", "po_date"],
        "contract": ["parties", "effective_date"],
        "annual_report": ["company_name", "fiscal_year"],
        "earnings_report": ["company_name", "quarter"],
        "bank_statement": ["account_number", "bank_name"],
    }

    def __init__(self):
        pass

    def calculate_quality_metrics(
        self, mcs_draft: Dict[str, Any], document_type: str = "unknown"
    ) -> Dict[str, Any]:
        """
        Calculates field-level confidence and finds anomalies in the MCS draft.
        
        Args:
            mcs_draft: The deterministic_taxonomy dict from taxonomy_node.
            document_type: The classified document type for field-specific checks.
        """
        quality = {
            "integrity": {
                "missing_mandatory_fields": [],
                "validation_errors": [],
                "conflicts": [],
                "ambiguities": [],
                "duplicates": []
            },
            "metrics": {
                "overall_confidence_score": 1.0,
                "field_level_confidence": {}
            }
        }
        
        # Check for mandatory fields based on document type
        mandatory = self.MANDATORY_TAXONOMY_FIELDS.get(document_type, [])
        missing: List[str] = []
        for field in mandatory:
            if not mcs_draft.get(field):
                missing.append(field)
        
        if missing:
            quality["integrity"]["missing_mandatory_fields"] = missing
            # Scale penalty by proportion of missing fields
            penalty = 0.05 * len(missing)
            quality["metrics"]["overall_confidence_score"] -= min(penalty, 0.3)
        
        # If the taxonomy dict is completely empty, apply a small penalty
        if not mcs_draft:
            quality["metrics"]["overall_confidence_score"] -= 0.05
            
        return quality

