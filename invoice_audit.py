"""Deterministic arithmetic checks for extracted invoice data."""

import math
from typing import Any


ROUNDING_TOLERANCE = 0.02


def audit_invoice(invoice: dict[str, Any]) -> list[str]:
    """Return arithmetic discrepancies that merit human review."""
    findings = []
    subtotal = invoice.get("subtotal")
    tax = invoice.get("tax")
    total = invoice.get("total_amount")
    line_items = invoice.get("line_items") or []

    if subtotal is not None and tax is not None and total is not None:
        expected_total = subtotal + tax
        if not math.isclose(expected_total, total, abs_tol=ROUNDING_TOLERANCE):
            findings.append(
                f"Subtotal plus tax is {expected_total:.2f}, but the invoice total is {total:.2f}."
            )

    if subtotal is not None and line_items and all(
        item.get("amount") is not None for item in line_items
    ):
        items_total = sum(item["amount"] for item in line_items)
        if not math.isclose(items_total, subtotal, abs_tol=ROUNDING_TOLERANCE):
            findings.append(
                f"Line items sum to {items_total:.2f}, but the subtotal is {subtotal:.2f}."
            )

    return findings