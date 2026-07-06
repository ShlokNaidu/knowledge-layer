import logging
import re
from typing import Dict, Any, List
from schemas.table_intelligence import InterpretedTable
from schemas.document_structure import DocumentStructureGraph

logger = logging.getLogger("inscriptor.financial_resolver")

# Mapping of keywords to schema keys
FINANCIAL_MAPPING = {
    "revenue": [r"\brevenue\b", r"\bnet\s+sales\b", r"\btotal\s+net\s+revenue\b"],
    "net_income": [r"\bnet\s+income\b", r"\bnet\s+earnings\b", r"\bnet\s+loss\b"],
    "operating_income": [r"\boperating\s+income\b", r"\bincome\s+from\s+operations\b"],
    "cash_flow": [r"\bcash\s+flow\b", r"\bnet\s+cash\s+provided\b", r"\bcash\s+provided\s+by\s+operating\b"],
    "ebitda": [r"\bebitda\b", r"\boperating\s+ebitda\b"],
    "operating_expenses": [r"\boperating\s+expenses\b", r"\btotal\s+operating\s+expenses\b"]
}

def clean_value(val_str: str) -> float | None:
    if not val_str:
        return None
    # Remove $ , () and text
    cleaned = re.sub(r'[^\d\.\-()]+', '', val_str)
    if '(' in cleaned and ')' in cleaned:
        cleaned = "-" + cleaned.replace('(', '').replace(')', '')
    try:
        if cleaned:
            return float(cleaned)
    except ValueError:
        pass
    return None

def resolve_financials(tables: List[InterpretedTable], structure_graph: DocumentStructureGraph = None) -> Dict[str, Any]:
    """
    Scans tables (and text as fallback) for numeric financial metrics and bypasses the LLM.
    Returns populated schema fields.
    """
    logger.info("Running Financial Resolver...")
    extracted_metrics: Dict[str, Any] = {}
    
    # 1. First pass: try to get from tables
    for table in tables:
        for row in table.structured_data:
            row_label = ""
            for k, v in row.items():
                if isinstance(v, str) and len(v) > 3 and not any(char.isdigit() for char in v):
                    row_label = v.lower()
                    break
            
            if not row_label:
                row_label = " ".join([str(v).lower() for v in row.values() if isinstance(v, str)])
            
            for metric_key, patterns in FINANCIAL_MAPPING.items():
                if metric_key in extracted_metrics:
                    continue
                
                for pattern in patterns:
                    if re.search(pattern, row_label):
                        # Collect all numeric candidates from the row,
                        # skipping the label column
                        candidates = []
                        for col_key, col_val in row.items():
                            col_str = str(col_val)
                            # Skip the cell that is the text label
                            if col_str.lower() == row_label:
                                continue
                            val = clean_value(col_str)
                            if val is None:
                                continue
                            # Skip likely non-monetary values:
                            # - row indices / small integers (abs < 100 with no comma/decimal in original)
                            # - percentages (original text contains %)
                            if '%' in col_str:
                                continue
                            if abs(val) < 100 and ',' not in col_str and '.' not in col_str:
                                continue
                            candidates.append(val)
                        
                        if candidates:
                            # Pick the largest absolute value (most likely the primary financial figure)
                            best_val = max(candidates, key=lambda v: abs(v))
                            extracted_metrics[metric_key] = {
                                "value": best_val,
                                "source_table": table.table_id,
                                "confidence": 1.0
                            }
                            logger.info(f"FOUND {metric_key} = {best_val} SOURCE={table.table_id}")
                        break

    # 2. Second pass: Fallback to text lines (especially for mocks/benchmarks lacking real tables)
    if structure_graph and len(extracted_metrics) < len(FINANCIAL_MAPPING):
        for sec in structure_graph.sections:
            lines = sec.text_content.split('\n')
            for line in lines:
                line_lower = line.lower()
                for metric_key, patterns in FINANCIAL_MAPPING.items():
                    if metric_key in extracted_metrics:
                        continue
                    
                    for pattern in patterns:
                        if re.search(pattern, line_lower):
                            # Try to extract number from this line
                            parts = line.split(':') if ':' in line else line.split()
                            for part in reversed(parts):
                                val = clean_value(part)
                                if val is not None:
                                    extracted_metrics[metric_key] = {
                                        "value": val,
                                        "source_table": sec.section_id,
                                        "confidence": 0.8
                                    }
                                    logger.info(f"FOUND {metric_key} = {val} SOURCE={sec.section_id}")
                                    break
                            break

    return extracted_metrics
