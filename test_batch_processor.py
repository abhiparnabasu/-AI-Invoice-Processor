import hashlib
from pathlib import Path

from batch_processor import process_invoice_batch
from invoice_store import InvoiceStore


class UploadedFile:
    def __init__(self, name: str, data: bytes):
        self.name = name
        self.data = data

    def getvalue(self) -> bytes:
        return self.data


def invoice(number: str) -> dict:
    return {
        "vendor_name": "Acme Supplies",
        "invoice_number": number,
        "invoice_date": "2026-12-10",
        "subtotal": 100.0,
        "tax": 18.0,
        "total_amount": 118.0,
        "currency": "INR",
        "line_items": [{"description": "Widget", "amount": 100.0}],
    }


def test_batch_skips_exact_duplicates_and_processes_remaining_files(tmp_path):
    store = InvoiceStore(tmp_path / "history.sqlite3")
    duplicate_bytes = b"already saved"
    file_hash = hashlib.sha256(duplicate_bytes).hexdigest()
    store.add_invoice(file_hash, "saved.pdf", invoice("INV-001"))
    called_with = []

    def process_file(file_path: str) -> dict:
        called_with.append(Path(file_path).read_bytes())
        return invoice("INV-002")

    outcomes = process_invoice_batch(
        [UploadedFile("copy.pdf", duplicate_bytes), UploadedFile("new.pdf", b"new invoice")],
        store,
        process_file,
    )

    assert [outcome["status"] for outcome in outcomes] == ["Duplicate", "Processed"]
    assert called_with == [b"new invoice"]


def test_batch_failure_does_not_stop_later_files(tmp_path):
    store = InvoiceStore(tmp_path / "history.sqlite3")

    def process_file(file_path: str) -> dict:
        content = Path(file_path).read_bytes()
        if content == b"invalid":
            raise ValueError("bad invoice")
        return invoice("INV-003")

    outcomes = process_invoice_batch(
        [UploadedFile("bad.pdf", b"invalid"), UploadedFile("good.pdf", b"valid")],
        store,
        process_file,
    )

    assert [outcome["status"] for outcome in outcomes] == ["Failed", "Processed"]
    assert outcomes[0]["message"] == "bad invoice"