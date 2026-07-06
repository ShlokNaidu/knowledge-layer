"""
Inscriptor V2 — Math Validator

Pure Python deterministic validation of mathematical calculations.
Extracted from tools/validate_calculations.py.
"""

from __future__ import annotations

from schemas.output import Anomaly


def validate_math(line_items: list[dict], stated_totals: dict) -> list[Anomaly]:
    """
    Verify all mathematical calculations in a document.

    Checks:
    - Each line item: quantity × rate == amount
    - Sum of line amounts == stated subtotal
    - Grand total: subtotal + sum(additions) - sum(subtractions) == stated grand total
    """
    anomalies: list[Anomaly] = []

    # ─── Step 1: Validate each line item ────────────────────
    calculated_subtotal = 0.0

    for i, item in enumerate(line_items):
        qty = _to_float(item.get("quantity", 0)) or 0.0
        rate = _to_float(item.get("rate") or item.get("unit_price") or item.get("price") or 0) or 0.0
        stated_amount = _to_float(item.get("amount", 0)) or 0.0

        calculated_amount = round(qty * rate, 2)
        match_found = _approx_equal(calculated_amount, stated_amount)
        
        # Check if there's tax applied
        tax_str = str(item.get("tax", "0"))
        if not match_found and tax_str and tax_str != "0" and tax_str != "None":
            tax_val = _to_float(tax_str.replace('%', '')) or 0.0
            if '%' in tax_str:
                calculated_with_tax = round(qty * rate * (1 + tax_val / 100.0), 2)
                if _approx_equal(calculated_with_tax, stated_amount):
                    match_found = True
                    calculated_amount = calculated_with_tax
            else:
                calculated_with_tax_pct = round(qty * rate * (1 + tax_val / 100.0), 2)
                calculated_with_tax_abs = round(qty * rate + tax_val, 2)
                if _approx_equal(calculated_with_tax_pct, stated_amount):
                    match_found = True
                    calculated_amount = calculated_with_tax_pct
                elif _approx_equal(calculated_with_tax_abs, stated_amount):
                    match_found = True
                    calculated_amount = calculated_with_tax_abs

        if not match_found:
            source_text = _get_source_text(item.get("amount"))
            anomaly_source = _determine_error_source(stated_amount, source_text)
            
            error_percentage = abs(stated_amount - calculated_amount) / max(calculated_amount, 1)
            
            if error_percentage < 0.01:
                pass  # Ignore microscopic rounding differences
            else:
                severity = "warning" if error_percentage < 0.10 else "critical"
                anomalies.append(
                    Anomaly(
                        field=f"line_item_{i + 1}_amount",
                        severity=severity,
                        anomaly_source=anomaly_source,
                        description=(
                            f"Line item {i + 1} math error: "
                            f"calculated ≈ {calculated_amount}, "
                            f"but document states {stated_amount}"
                        ),
                        expected=str(calculated_amount),
                        found=str(stated_amount),
                    )
                )

        calculated_subtotal += stated_amount

    calculated_subtotal = round(calculated_subtotal, 2)

    # ─── Step 2: Validate subtotal ──────────────────────────
    stated_subtotal = _to_float(stated_totals.get("subtotal"))
    if stated_subtotal is not None:
        if not _approx_equal(calculated_subtotal, stated_subtotal):
            source_text = _get_source_text(stated_totals.get("subtotal"))
            anomaly_source = _determine_error_source(stated_subtotal, source_text)
            anomalies.append(
                Anomaly(
                    field="subtotal",
                    severity="critical",
                    anomaly_source=anomaly_source,
                    description=(
                        f"Subtotal mismatch: calculated {calculated_subtotal}, "
                        f"document states {stated_subtotal}"
                    ),
                    expected=str(calculated_subtotal),
                    found=str(stated_subtotal),
                )
            )

    # ─── Step 3: Validate grand total using adjustments ─────
    stated_grand_total = _to_float(stated_totals.get("grand_total"))
    adjustments = stated_totals.get("adjustments")

    if stated_grand_total is not None:
        base = stated_subtotal if stated_subtotal is not None else calculated_subtotal

        additions = 0.0
        subtractions = 0.0
        
        if isinstance(adjustments, (float, int)):
            if adjustments > 0:
                additions = float(adjustments)
            else:
                subtractions = abs(float(adjustments))
        else:
            if not adjustments:
                adjustments = []
            elif not isinstance(adjustments, list):
                adjustments = [adjustments]
                
            for adj in adjustments:
                if not isinstance(adj, dict):
                    continue
                
                # Check if it's a provenance object wrapper
                if "value" in adj and "source_text" in adj and "amount" not in adj:
                    val = _to_float(adj.get("value"))
                    if val is not None:
                        if val > 0:
                            additions += float(val)
                        else:
                            subtractions += abs(float(val))
                    continue
                
                amt = _to_float(adj.get("amount", 0)) or 0.0
                amt = abs(amt)  # Type field dictates the sign, so use absolute value
                if adj.get("type") == "addition":
                    additions += amt
                elif adj.get("type") == "subtraction":
                    subtractions += amt

        calculated_grand_total = round(base + additions - subtractions, 2)

        if not _approx_equal(calculated_grand_total, stated_grand_total):
            source_text = _get_source_text(stated_totals.get("grand_total"))
            anomaly_source = _determine_error_source(stated_grand_total, source_text)
            anomalies.append(
                Anomaly(
                    field="grand_total",
                    severity="critical",
                    anomaly_source=anomaly_source,
                    description=(
                        f"Grand total mismatch: "
                        f"{base} + {additions} - {subtractions} = {calculated_grand_total}, "
                        f"but document states {stated_grand_total}"
                    ),
                    expected=str(calculated_grand_total),
                    found=str(stated_grand_total),
                )
            )

    # ─── Step 4: Negative quantities ────────────────────────
    for i, item in enumerate(line_items):
        qty = _to_float(item.get("quantity", 0))
        if qty is not None and qty < 0:
            anomalies.append(
                Anomaly(
                    field=f"line_item_{i + 1}_quantity",
                    severity="warning",
                    description=f"Negative quantity in line item {i + 1}: {qty}",
                    expected="≥ 0",
                    found=str(qty),
                )
            )

    return anomalies


def _to_float(val) -> float | None:
    if val is None:
        return None
    if isinstance(val, dict):
        val = val.get("value")
    if val is None:
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None

def _get_source_text(val) -> str | None:
    if isinstance(val, dict):
        return val.get("source_text")
    return None

def _determine_error_source(stated_amount, source_text) -> str:
    """If the stated amount exactly matches the text in the document, the vendor made a math mistake."""
    if not source_text:
        return "extraction_error"
    # Basic check if the stated amount is actually written in the text
    # (e.g., if stated_amount is 100.0, and source_text is '100.00', it's a document error)
    try:
        source_val = float(source_text.replace(',', ''))
        if _approx_equal(stated_amount, source_val):
            return "document_error"
    except (ValueError, TypeError):
        pass
    return "extraction_error"


def _approx_equal(a: float, b: float, tolerance: float = None) -> bool:
    if a is None or b is None:
        return False
    if tolerance is None:
        tolerance = max(1.0, abs(a) * 0.005)
    return abs(a - b) <= tolerance
