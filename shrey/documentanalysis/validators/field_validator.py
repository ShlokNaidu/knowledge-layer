"""
Inscriptor V2 — Field Validator

Pure Python validation for mandatory fields per document type.
"""

from __future__ import annotations

from schemas.output import Anomaly

# Mandatory fields per document type
MANDATORY_FIELDS: dict[str, list[str]] = {
    "invoice": [
        "vendor_name", "invoice_number", "invoice_date",
        "line_items", "subtotal", "grand_total",
    ],
    "purchase_order": [
        "po_number", "po_date", "vendor_name",
        "line_items", "grand_total",
    ],
    "contract": [
        "parties", "contract_type", "start_date", "end_date",
    ],
    "resume": [
        "name", "skills", "experience_years",
    ],
}


def validate_fields(doc_type: str, data: dict) -> tuple[list[Anomaly], list[str]]:
    """
    Validate mandatory field presence for a document type.

    Returns:
        Tuple of (anomalies, list_of_missing_field_names).
    """
    anomalies: list[Anomaly] = []
    missing: list[str] = []

    mandatory = MANDATORY_FIELDS.get(doc_type, [])

    for field in mandatory:
        val = data.get(field)
        if val is None or val == "" or val == []:
            missing.append(field)
            anomalies.append(
                Anomaly(
                    field=field,
                    severity="warning",
                    description=f"Missing mandatory {doc_type} field: {field}",
                    expected="Non-empty value",
                    found="null/empty",
                )
            )

    # Check for empty line_items array
    line_items = data.get("line_items")
    if isinstance(line_items, list) and len(line_items) == 0 and doc_type in ("invoice", "purchase_order"):
        if "line_items" not in missing:
            anomalies.append(
                Anomaly(
                    field="line_items",
                    severity="warning",
                    description="Line items array is empty — no items extracted.",
                    expected="At least 1 line item",
                    found="0",
                )
            )

    # Check for negative amounts in line items
    if isinstance(line_items, list):
        for i, item in enumerate(line_items):
            if isinstance(item, dict):
                amount = item.get("amount")
                if amount is not None:
                    try:
                        if float(amount) < 0:
                            anomalies.append(
                                Anomaly(
                                    field=f"line_item_{i + 1}_amount",
                                    severity="warning",
                                    description=f"Negative amount in line item {i + 1}: {amount}",
                                    expected="≥ 0",
                                    found=str(amount),
                                )
                            )
                    except (ValueError, TypeError):
                        pass

    return anomalies, missing
