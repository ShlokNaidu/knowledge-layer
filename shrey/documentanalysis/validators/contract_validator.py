"""
Inscriptor V2 — Contract Validator

Pure Python validation for contract-specific rules.
"""

from __future__ import annotations

from schemas.output import Anomaly

# Key clauses that should be present in a well-structured contract
EXPECTED_CLAUSES = [
    "termination",
    "confidentiality",
    "indemnity",
    "liability",
    "payment",
    "governing law",
]


def validate_contract(data: dict, semantic_context: str | None = None) -> list[Anomaly]:
    """Validate contract-specific business rules."""
    anomalies: list[Anomaly] = []

    # If the semantic context indicates this isn't a true legal contract, relax validation
    is_strict_legal = True
    if semantic_context:
        context_lower = semantic_context.lower()
        if any(w in context_lower for w in ["strategy", "report", "analysis", "business plan"]):
            is_strict_legal = False

    # Check parties are present and non-empty
    parties = data.get("parties", [])
    if is_strict_legal and (not parties or not isinstance(parties, list) or len(parties) < 2):
        anomalies.append(
            Anomaly(
                field="parties",
                severity="warning",
                description="Contract should have at least 2 identified parties.",
                expected="≥ 2 parties",
                found=str(len(parties) if isinstance(parties, list) else 0),
            )
        )

    # Check for key clause presence (if clause analysis was extracted)
    key_clauses = data.get("key_clauses", [])
    if is_strict_legal and isinstance(key_clauses, list) and key_clauses:
        clause_texts = " ".join(
            str(c.get("clause", "")).lower() + " " + str(c.get("summary", "")).lower()
            for c in key_clauses if isinstance(c, dict)
        )
        for expected in EXPECTED_CLAUSES:
            if expected not in clause_texts:
                anomalies.append(
                    Anomaly(
                        field="key_clauses",
                        severity="info",
                        description=f"Missing expected clause: '{expected}'.",
                        expected=f"Clause about {expected}",
                        found="Not found",
                    )
                )

    return anomalies
