from invoice_audit import audit_invoice


def test_audit_reports_total_and_line_item_mismatches():
    invoice = {
        "subtotal": 100.0,
        "tax": 10.0,
        "total_amount": 112.0,
        "line_items": [{"amount": 60.0}, {"amount": 30.0}],
    }

    findings = audit_invoice(invoice)

    assert len(findings) == 2
    assert "Subtotal plus tax is 110.00" in findings[0]
    assert "Line items sum to 90.00" in findings[1]


def test_audit_accepts_totals_within_rounding_tolerance():
    invoice = {
        "subtotal": 19.99,
        "tax": 2.00,
        "total_amount": 21.98,
        "line_items": [{"amount": 19.99}],
    }

    assert audit_invoice(invoice) == []


def test_audit_skips_checks_when_source_amounts_are_missing():
    invoice = {
        "subtotal": 100.0,
        "total_amount": 118.0,
        "line_items": [{"description": "Unpriced item", "amount": None}],
    }

    assert audit_invoice(invoice) == []