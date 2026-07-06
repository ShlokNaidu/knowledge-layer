"""
Inscriptor V2 — Date Validator

Pure Python validation for date fields:
- Invoice date ≤ due date
- Dates are not unreasonably far in the future
- Date format consistency
"""

from __future__ import annotations

from datetime import datetime
from dateutil import parser

from schemas.output import Anomaly

# Common date formats to try parsing
DATE_FORMATS = [
    "%d/%m/%Y", "%m/%d/%Y", "%Y-%m-%d",
    "%d-%m-%Y", "%m-%d-%Y",
    "%d %b %Y", "%b %d %Y", "%b %d, %Y",
    "%d %B %Y", "%B %d %Y", "%B %d, %Y",
    "%d.%m.%Y", "%Y.%m.%d",
]


def validate_dates(data: dict) -> list[Anomaly]:
    """Validate date fields in extracted data."""
    anomalies: list[Anomaly] = []

    # Parse relevant dates
    invoice_date = _parse_date(data.get("invoice_date"))
    due_date = _parse_date(data.get("due_date"))
    po_date = _parse_date(data.get("po_date"))
    start_date = _parse_date(data.get("start_date"))
    end_date = _parse_date(data.get("end_date"))
    transaction_date = _parse_date(data.get("transaction_date"))

    now = datetime.now()

    # Invoice date should not be in the far future (> 30 days)
    if invoice_date and (invoice_date - now).days > 30:
        anomalies.append(
            Anomaly(
                field="invoice_date",
                severity="warning",
                description=f"Invoice date '{data.get('invoice_date')}' is more than 30 days in the future.",
                expected="On or before today + 30 days",
                found=data.get("invoice_date"),
            )
        )

    # Due date should be on or after invoice date
    if invoice_date and due_date and due_date < invoice_date:
        anomalies.append(
            Anomaly(
                field="due_date",
                severity="critical",
                description=(
                    f"Due date '{data.get('due_date')}' is before "
                    f"invoice date '{data.get('invoice_date')}'."
                ),
                expected=f"On or after {data.get('invoice_date')}",
                found=data.get("due_date"),
            )
        )

    # Contract: start_date should be before end_date
    if start_date and end_date and end_date < start_date:
        anomalies.append(
            Anomaly(
                field="end_date",
                severity="critical",
                description=(
                    f"Contract end date '{data.get('end_date')}' is before "
                    f"start date '{data.get('start_date')}'."
                ),
                expected=f"After {data.get('start_date')}",
                found=data.get("end_date"),
            )
        )

    # PO date should not be in the far future
    if po_date and (po_date - now).days > 30:
        anomalies.append(
            Anomaly(
                field="po_date",
                severity="warning",
                description=f"PO date '{data.get('po_date')}' is more than 30 days in the future.",
                expected="On or before today + 30 days",
                found=data.get("po_date"),
            )
        )

    # Transaction date should not be in the future (sanity check for SEC filings)
    if transaction_date and (transaction_date - now).days > 0:
        anomalies.append(
            Anomaly(
                field="transaction_date",
                severity="critical",
                description=f"Transaction date '{data.get('transaction_date')}' is in the future.",
                expected="On or before today",
                found=data.get("transaction_date"),
            )
        )

    return anomalies


def _parse_date(date_str: str | None) -> datetime | None:
    """Try to parse a date string using common formats."""
    if not date_str or not isinstance(date_str, str):
        return None

    date_str = date_str.strip()

    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue

    return None
