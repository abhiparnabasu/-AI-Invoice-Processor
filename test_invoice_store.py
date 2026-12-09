import pytest

from invoice_store import DuplicateInvoiceError, InvoiceStore


def make_invoice(vendor: str, number: str, total: float, currency: str = "INR") -> dict:
    return {
        "vendor_name": vendor,
        "invoice_number": number,
        "invoice_date": "2026-12-10",
        "total_amount": total,
        "currency": currency,
    }


def test_exact_file_duplicate_returns_stored_invoice(tmp_path):
    store = InvoiceStore(tmp_path / "history.sqlite3")
    invoice = make_invoice("Acme Supplies", "INV-001", 120.0)
    store.add_invoice("file-hash", "invoice.png", invoice)

    existing = store.find_by_file_hash("file-hash")

    assert existing["invoice"] == invoice
    with pytest.raises(DuplicateInvoiceError, match="file contents"):
        store.add_invoice("file-hash", "copy.png", invoice)


def test_identity_duplicate_ignores_case_and_punctuation(tmp_path):
    store = InvoiceStore(tmp_path / "history.sqlite3")
    store.add_invoice("hash-one", "first.png", make_invoice("Acme Supplies", "INV-001", 120.0))

    existing = store.find_by_identity("ACME-SUPPLIES", "inv 001")

    assert existing["filename"] == "first.png"
    with pytest.raises(DuplicateInvoiceError, match="vendor and invoice number"):
        store.add_invoice("hash-two", "second.pdf", make_invoice("ACME Supplies", "inv 001", 120.0))


def test_search_and_summary_keep_currencies_separate(tmp_path):
    store = InvoiceStore(tmp_path / "history.sqlite3")
    store.add_invoice("hash-one", "first.png", make_invoice("Acme", "INV-001", 120.0, "INR"))
    store.add_invoice("hash-two", "second.png", make_invoice("Acme", "INV-002", 10.0, "USD"))

    assert len(store.list_invoices("INV-002")) == 1
    assert store.spending_summary() == [
        {"Vendor": "Acme", "Currency": "INR", "Total": 120.0, "Invoices": 1},
        {"Vendor": "Acme", "Currency": "USD", "Total": 10.0, "Invoices": 1},
    ]