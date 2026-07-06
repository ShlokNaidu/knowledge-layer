"""
Inscriptor V2 — GST Validator

Pure Python validation for Indian business identifiers:
GSTIN, PAN, HSN/SAC codes.
Extracted from tools/validate_indian_business_fields.py.
"""

from __future__ import annotations

import re

from schemas.output import Anomaly

# ─── Patterns ───────────────────────────────────────────────────
GSTIN_PATTERN = re.compile(
    r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[0-9A-Z]{1}Z[0-9A-Z]{1}$"
)
GSTIN_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
VALID_STATE_CODES = {str(i).zfill(2) for i in range(1, 39)}

PAN_PATTERN = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]{1}$")
PAN_ENTITY_TYPES = {
    "A": "Association of Persons", "B": "Body of Individuals",
    "C": "Company", "F": "Firm", "G": "Government", "H": "HUF",
    "L": "Local Authority", "J": "Artificial Juridical Person",
    "P": "Individual", "T": "Trust",
}

HSN_PATTERN = re.compile(r"^[0-9]{4,8}$")


def _determine_error_source(found_value: str, source_text: str | None, raw_text: str = "") -> str:
    # If the value perfectly matches the text on the page, the vendor made the error
    if source_text and found_value.strip().upper() == source_text.strip().upper():
        return "document_error"
    # If LLM didn't return source_text but the extracted value is literally present in the raw document text
    if not source_text and raw_text and found_value.strip().upper() in raw_text.upper():
        return "document_error"
    return "extraction_error"

def validate_gst(data: dict, is_ocr: bool = False, raw_text: str = "") -> list[Anomaly]:
    """Validate all GST-related fields in extracted data.
    
    Args:
        data: Extracted structured data dict.
        is_ocr: If True, downgrade format violations from 'critical' to 'warning'
                since OCR text extraction doesn't guarantee perfect character recovery.
        raw_text: The concatenated full text of the original document.
    """
    anomalies: list[Anomaly] = []

    # Validate GSTIN fields
    for field_name in ("vendor_gstin", "buyer_gstin", "gstin"):
        obj = data.get(field_name)
        if obj is None:
            continue
        val = obj.get("value") if isinstance(obj, dict) else obj
        source_text = obj.get("source_text") if isinstance(obj, dict) else None
        if val and isinstance(val, str):
            anomalies.extend(_validate_gstin(val, field_name, source_text, is_ocr, raw_text))

    # Validate PAN fields
    for field_name in ("vendor_pan", "buyer_pan", "pan"):
        obj = data.get(field_name)
        if obj is None:
            continue
        val = obj.get("value") if isinstance(obj, dict) else obj
        source_text = obj.get("source_text") if isinstance(obj, dict) else None
        if val and isinstance(val, str):
            anomalies.extend(_validate_pan(val, field_name, source_text, is_ocr, raw_text))

    # Validate HSN/SAC codes in line items
    line_items = data.get("line_items", [])
    for i, item in enumerate(line_items):
        if isinstance(item, dict):
            obj = item.get("hsn_sac")
            hsn = obj.get("value") if isinstance(obj, dict) else obj
            source_text = obj.get("source_text") if isinstance(obj, dict) else None
            
            if hsn and isinstance(hsn, str):
                if not HSN_PATTERN.match(hsn):
                    # Only report if it's purely numeric but wrong length, skipping alphanumeric SKUs
                    if any(char.isdigit() for char in hsn) and not any(char.isalpha() for char in hsn):
                        anomalies.append(
                            Anomaly(
                                field=f"line_item_{i + 1}_hsn",
                                severity="warning",
                                anomaly_source=_determine_error_source(hsn, source_text),
                                description=f"HSN/SAC code '{hsn}' is not a valid 4–8 digit code.",
                                expected="4 to 8 digits",
                                found=hsn,
                            )
                        )

    # Cross-validate GSTIN ↔ PAN consistency
    for gstin_field, pan_field in [("vendor_gstin", "vendor_pan"), ("buyer_gstin", "buyer_pan")]:
        g_obj = data.get(gstin_field)
        p_obj = data.get(pan_field)
        gstin = g_obj.get("value") if isinstance(g_obj, dict) else g_obj
        pan = p_obj.get("value") if isinstance(p_obj, dict) else p_obj
        
        g_source = g_obj.get("source_text") if isinstance(g_obj, dict) else None
        p_source = p_obj.get("source_text") if isinstance(p_obj, dict) else None

        if gstin and isinstance(gstin, str) and pan and isinstance(pan, str) and len(gstin) >= 12:
            embedded_pan = gstin[2:12]
            if embedded_pan != pan:
                # If the PAN text in the document doesn't match the GSTIN text in the document, it's a doc error
                anomaly_source = "validation_error"
                if g_source and p_source and g_source.strip().upper() == gstin.strip().upper() and p_source.strip().upper() == pan.strip().upper():
                    anomaly_source = "document_error"
                anomalies.append(
                    Anomaly(
                        field=pan_field,
                        severity="critical",
                        anomaly_source=anomaly_source,
                        description=(
                            f"PAN '{pan}' does not match PAN embedded in GSTIN "
                            f"'{gstin}' (embedded: {embedded_pan})."
                        ),
                        expected=embedded_pan,
                        found=pan,
                    )
                )

    return anomalies


def _validate_gstin(gstin: str, field_name: str, source_text: str | None = None, is_ocr: bool = False, raw_text: str = "") -> list[Anomaly]:
    """Validate a single GSTIN value."""
    anomalies: list[Anomaly] = []
    gstin = gstin.strip().upper()
    anomaly_source = _determine_error_source(gstin, source_text, raw_text)
    # OCR documents get 'warning' instead of 'critical' for format issues
    format_severity = "warning" if is_ocr else "critical"

    if len(gstin) != 15:
        anomalies.append(
            Anomaly(field=field_name, severity=format_severity, anomaly_source=anomaly_source,
                    description=f"GSTIN '{gstin}' must be exactly 15 characters (found {len(gstin)}).",
                    expected="15 characters", found=str(len(gstin)))
        )
        return anomalies

    if not GSTIN_PATTERN.match(gstin):
        anomalies.append(
            Anomaly(field=field_name, severity=format_severity, anomaly_source=anomaly_source,
                    description=f"GSTIN '{gstin}' does not match the expected format.",
                    expected="Format: 2-digit state + 10-char PAN + 1Z1", found=gstin)
        )
        return anomalies

    state_code = gstin[:2]
    if state_code not in VALID_STATE_CODES:
        anomalies.append(
            Anomaly(field=field_name, severity=format_severity, anomaly_source=anomaly_source,
                    description=f"GSTIN '{gstin}' has invalid state code '{state_code}'.",
                    expected="01-38", found=state_code)
        )

    # Checksum validation
    expected_check = _calculate_gstin_checksum(gstin[:14])
    if expected_check and gstin[14] != expected_check:
        anomalies.append(
            Anomaly(field=field_name, severity=format_severity, anomaly_source=anomaly_source,
                    description=f"GSTIN '{gstin}' has an invalid checksum digit.",
                    expected=expected_check, found=gstin[14])
        )

    return anomalies


def _calculate_gstin_checksum(gstin_14: str) -> str | None:
    """Calculate the check digit for the first 14 characters of a GSTIN."""
    try:
        total = 0
        for i, char in enumerate(gstin_14):
            idx = GSTIN_CHARS.index(char)
            factor = (2 if (i + 1) % 2 == 0 else 1)
            product = idx * factor
            total += (product // 36) + (product % 36)
        remainder = total % 36
        check_digit = (36 - remainder) % 36
        return GSTIN_CHARS[check_digit]
    except (ValueError, IndexError):
        return None


def _validate_pan(pan: str, field_name: str, source_text: str | None = None, is_ocr: bool = False, raw_text: str = "") -> list[Anomaly]:
    """Validate a single PAN value."""
    anomalies: list[Anomaly] = []
    pan = pan.strip().upper()
    anomaly_source = _determine_error_source(pan, source_text, raw_text)
    format_severity = "warning" if is_ocr else "critical"

    if len(pan) != 10:
        anomalies.append(
            Anomaly(field=field_name, severity=format_severity, anomaly_source=anomaly_source,
                    description=f"PAN '{pan}' must be exactly 10 characters.",
                    expected="10 characters", found=str(len(pan)))
        )
        return anomalies

    if not PAN_PATTERN.match(pan):
        anomalies.append(
            Anomaly(field=field_name, severity=format_severity, anomaly_source=anomaly_source,
                    description=f"PAN '{pan}' does not match expected format (AAAAA9999A).",
                    expected="Format: 5 letters + 4 digits + 1 letter", found=pan)
        )

    return anomalies
