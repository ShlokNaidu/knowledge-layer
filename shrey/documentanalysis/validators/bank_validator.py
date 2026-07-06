"""
Inscriptor V2.5 — Bank Statement Validator

Pure Python validation for bank statement-specific rules, including cashflow analysis.
"""

from __future__ import annotations

from schemas.output import Anomaly

def validate_bank_statement(data: dict) -> list[Anomaly]:
    """Validate bank statement math and transaction integrity."""
    anomalies: list[Anomaly] = []

    opening = data.get("opening_balance")
    closing = data.get("closing_balance")
    tot_credits = data.get("total_credits")
    tot_debits = data.get("total_debits")
    transactions = data.get("transactions", [])

    # Ensure everything is a float
    try: opening = float(opening) if opening is not None else 0.0
    except ValueError: opening = 0.0
    try: closing = float(closing) if closing is not None else 0.0
    except ValueError: closing = 0.0
    try: tot_credits = float(tot_credits) if tot_credits is not None else 0.0
    except ValueError: tot_credits = 0.0
    try: tot_debits = float(tot_debits) if tot_debits is not None else 0.0
    except ValueError: tot_debits = 0.0

    if not transactions or not isinstance(transactions, list):
        anomalies.append(
            Anomaly(
                field="transactions",
                severity="warning",
                description="No transactions found in bank statement.",
                expected="List of transactions",
                found="Empty or invalid",
            )
        )
        return anomalies

    # Validate individual transaction sums
    calc_credits = 0.0
    calc_debits = 0.0
    for txn in transactions:
        if not isinstance(txn, dict): continue
        amt = txn.get("amount")
        try: amt = float(amt) if amt is not None else 0.0
        except ValueError: amt = 0.0
        
        t_type = str(txn.get("type", "")).lower()
        if t_type == "credit":
            calc_credits += amt
        elif t_type == "debit":
            calc_debits += amt

    # Compare calculated sums to stated totals
    if abs(calc_credits - tot_credits) > 1.0:
        anomalies.append(
            Anomaly(
                field="total_credits",
                severity="critical",
                description="Sum of extracted credit transactions does not match stated total_credits.",
                expected=str(round(calc_credits, 2)),
                found=str(round(tot_credits, 2)),
            )
        )

    if abs(calc_debits - tot_debits) > 1.0:
        anomalies.append(
            Anomaly(
                field="total_debits",
                severity="critical",
                description="Sum of extracted debit transactions does not match stated total_debits.",
                expected=str(round(calc_debits, 2)),
                found=str(round(tot_debits, 2)),
            )
        )

    # Validate overall cashflow: opening + credits - debits = closing
    # Using the stated totals (or calculated if stated totals are 0)
    credits_to_use = tot_credits if tot_credits > 0 else calc_credits
    debits_to_use = tot_debits if tot_debits > 0 else calc_debits
    
    expected_closing = opening + credits_to_use - debits_to_use
    if abs(expected_closing - closing) > 1.0:
        anomalies.append(
            Anomaly(
                field="closing_balance",
                severity="critical",
                description="Cashflow mismatch. Opening + Credits - Debits != Closing.",
                expected=str(round(expected_closing, 2)),
                found=str(round(closing, 2)),
            )
        )

    return anomalies
