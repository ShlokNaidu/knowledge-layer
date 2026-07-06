"""
Inscriptor V7 — Phase 6: Table Intelligence Engine
Classifies and interprets tables deterministically.
Converts physical grid cells into structured list of dictionaries.
"""

import logging
import re
from typing import List, Dict, Any
from schemas.document_structure import RawDocument, DocTable
from schemas.table_intelligence import InterpretedTable

logger = logging.getLogger("inscriptor.table_engine")

def classify_table(csv_text: str) -> str:
    """Deterministically classify a table based on heuristics."""
    text = csv_text.lower()
    if any(k in text for k in ["revenue", "assets", "liabilities", "cash flow", "income", "expense", "balance sheet"]):
        return "Financial"
    if any(k in text for k in ["risk", "likelihood", "impact", "mitigation"]):
        return "RiskMatrix"
    if any(k in text for k in ["metric", "kpi", "dau", "mau", "growth"]):
        return "KPI"
    if any(k in text for k in ["invoice", "po", "qty", "unit price", "amount"]):
        return "Transactional"
    return "Generic"

def format_as_structured_data(cells: List[List[str]]) -> List[Dict[str, Any]]:
    """Convert a 2D list of cells into a list of dictionaries."""
    if not cells or len(cells) < 2:
        return []
        
    # Assume first row is header
    raw_headers = cells[0]
    # Clean headers and ensure uniqueness
    headers = []
    for i, h in enumerate(raw_headers):
        clean_h = str(h).replace('\n', ' ').strip()
        if not clean_h:
            clean_h = f"col_{i}"
        headers.append(clean_h)
        
    structured_data = []
    for row in cells[1:]:
        row_dict = {}
        for i, cell in enumerate(row):
            if i < len(headers):
                row_dict[headers[i]] = str(cell).replace('\n', ' ').strip()
        # Only add if row is not completely empty
        if any(row_dict.values()):
            structured_data.append(row_dict)
            
    return structured_data

def _to_float(val) -> float:
    if val is None:
        return 0.0
    try:
        return float(str(val).replace(',', '').strip())
    except (ValueError, TypeError):
        return 0.0

def extract_transactional_line_items(structured_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Deterministically map generic table columns to canonical purchase order / invoice fields."""
    line_items = []
    
    col_map = {
        "description": [r"description", r"item", r"product", r"particulars", r"name"],
        "quantity": [r"quantity", r"qty"],
        "unit_price": [r"rate", r"unit price", r"price"],
        "tax": [r"tax", r"gst", r"cgst", r"sgst", r"igst"],
        "amount": [r"amount", r"total", r"net amount"]
    }
    
    for row in structured_data:
        item = {}
        trace = {}
        for key, val in row.items():
            key_lower = key.lower()
            for target_field, aliases in col_map.items():
                if target_field not in item:
                    if any(re.search(rf'\b{re.escape(a)}\b', key_lower) for a in aliases):
                        if target_field in ["quantity", "unit_price", "tax", "amount"]:
                            item[target_field] = {"value": val, "source_text": val} # Provenance
                        else:
                            item[target_field] = val
                            
                        trace[target_field] = {"column_header": key, "source_cell_text": val}
                        break
        
        # Add sanity constraints
        qty_val = _to_float(item.get("quantity", {}).get("value", 0) if isinstance(item.get("quantity"), dict) else item.get("quantity"))
        rate_val = _to_float(item.get("unit_price", {}).get("value", 0) if isinstance(item.get("unit_price"), dict) else item.get("unit_price"))
        amount_val = _to_float(item.get("amount", {}).get("value", 0) if isinstance(item.get("amount"), dict) else item.get("amount"))
        
        # Constraint 1: reject unit_price > amount when quantity >= 1
        if rate_val > 0 and amount_val > 0 and qty_val >= 1:
            if rate_val > amount_val:
                logger.warning(f"Rejecting deterministic row due to constraint (rate > amount): {item}")
                continue
                
        # Constraint 2: reject quantity * rate > 100x amount
        if qty_val > 0 and rate_val > 0 and amount_val > 0:
            if qty_val * rate_val > 100 * amount_val:
                logger.warning(f"Rejecting deterministic row due to constraint (qty*rate > 100*amount): {item}")
                continue
                
        # Heuristic: must have at least description or amount to be a valid line item
        if "description" in item or "amount" in item:
            line_items.append(item)
            
    return line_items

def interpret_table(table: DocTable) -> InterpretedTable:
    """Classify and format data from a single table deterministically."""
    # Heuristic: skip tiny tables or tables with no valid rows
    if not table.cells or len(table.cells) < 2:
        return InterpretedTable(
            table_id=table.table_id,
            page=table.page,
            table_type="Generic",
            structured_data=[]
        )
        
    table_type = classify_table(table.raw_csv[:1000])
    structured_data = format_as_structured_data(table.cells)
    
    logger.info(f"Reconstructed Table Data BEFORE JSON Conversion: {table.cells}")
    
    if table_type == "Transactional":
        transactional_data = extract_transactional_line_items(structured_data)
        # Only overwrite if we successfully mapped columns
        if transactional_data and len(transactional_data[0]) >= 2:
            structured_data = transactional_data
    
    return InterpretedTable(
        table_id=table.table_id,
        page=table.page,
        table_type=table_type,
        structured_data=structured_data
    )

async def build_table_intelligence(raw_doc: RawDocument) -> tuple[List[InterpretedTable], dict]:
    """Phase 6: Process all tables deterministically (Zero LLM Tokens)."""
    logger.info("Phase 6: Building Table Intelligence (Deterministic JSON)")
    
    all_tables = []
    for page in raw_doc.pages:
        all_tables.extend(page.tables)
        
    if not all_tables:
        return [], {}
        
    interpreted_tables = [interpret_table(t) for t in all_tables]
    
    logger.info(f"Phase 6 Complete: Formatted {len(interpreted_tables)} tables into structured JSON.")
    return interpreted_tables, {} # Zero tokens used

def serialize_table_for_chunking(table: DocTable, token_limit: int = 3000) -> str:
    """
    Serializes a table to Markdown. If it exceeds the estimated token limit,
    summarizes it using pandas.DataFrame.describe() to enforce atomicity.
    """
    import pandas as pd
    
    # Simple token estimate (4 chars = 1 token approx)
    csv_text = table.raw_csv
    if len(csv_text) / 4 < token_limit:
        return f"Table Data (ID: {table.table_id}):\n{csv_text}"
        
    try:
        # Convert to pandas
        if not table.cells or len(table.cells) < 2:
            return f"Table Data (ID: {table.table_id}): [Large unparseable table]"
            
        headers = table.cells[0]
        data = table.cells[1:]
        
        # Pad headers if necessary
        if len(headers) < len(data[0]):
            headers.extend([f"col_{i}" for i in range(len(headers), len(data[0]))])
        elif len(headers) > len(data[0]):
            headers = headers[:len(data[0])]
            
        df = pd.DataFrame(data, columns=headers)
        
        # Try to cast to numeric for meaningful describe()
        for col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='ignore')
            
        desc = df.describe(include='all').to_string()
        
        return (
            f"Table Data (ID: {table.table_id}) [TRUNCATED - Summary Follows]:\n"
            f"Columns: {', '.join(headers)}\n"
            f"Row count: {len(data)}\n"
            f"Summary Stats:\n{desc}\n"
            f"(Full table stored separately under {table.table_id})"
        )
    except Exception as e:
        logger.error(f"Failed to summarize table {table.table_id}: {e}")
        return f"Table Data (ID: {table.table_id}): [Large table, {len(table.cells)} rows]"
