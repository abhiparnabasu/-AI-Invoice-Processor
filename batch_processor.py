"""Sequential batch processing for uploaded invoice files."""

import hashlib
import json
import tempfile
from pathlib import Path
from typing import Any, Callable

from pydantic import ValidationError

from invoice_audit import audit_invoice
from invoice_store import DuplicateInvoiceError, InvoiceStore


def process_invoice_batch(
    uploaded_files: list[Any],
    store: InvoiceStore,
    process_file: Callable[[str], dict[str, Any]],
    on_progress: Callable[[int, int, str], None] | None = None,
) -> list[dict[str, Any]]:
    """Process each upload independently and return one outcome per file."""
    outcomes = []
    total = len(uploaded_files)

    for index, uploaded_file in enumerate(uploaded_files, start=1):
        filename = str(uploaded_file.name).replace("\\", "/").rsplit("/", 1)[-1]
        if on_progress is not None:
            on_progress(index - 1, total, filename)

        try:
            file_bytes = uploaded_file.getvalue()
            file_hash = hashlib.sha256(file_bytes).hexdigest()
            existing = store.find_by_file_hash(file_hash)
            if existing is not None:
                outcomes.append(
                    {
                        "filename": filename,
                        "status": "Duplicate",
                        "message": f"Exact file already saved as {existing['filename']}; model call skipped.",
                        "invoice": existing["invoice"],
                        "findings": audit_invoice(existing["invoice"]),
                    }
                )
                continue

            suffix = Path(filename).suffix.lower()
            with tempfile.TemporaryDirectory() as temporary_directory:
                temp_path = Path(temporary_directory) / f"upload{suffix}"
                temp_path.write_bytes(file_bytes)
                invoice = process_file(str(temp_path))

            try:
                store.add_invoice(file_hash, filename, invoice)
            except DuplicateInvoiceError as exc:
                outcomes.append(
                    {
                        "filename": filename,
                        "status": "Duplicate",
                        "message": f"Already saved by {exc.reason}: {exc.existing_invoice['filename']}.",
                        "invoice": exc.existing_invoice["invoice"],
                        "findings": audit_invoice(exc.existing_invoice["invoice"]),
                    }
                )
                continue

            findings = audit_invoice(invoice)
            outcomes.append(
                {
                    "filename": filename,
                    "status": "Needs review" if findings else "Processed",
                    "message": "Arithmetic checks found discrepancies." if findings else "Saved to invoice history.",
                    "invoice": invoice,
                    "findings": findings,
                }
            )
        except (ValidationError, RuntimeError, OSError, json.JSONDecodeError, ValueError) as exc:
            outcomes.append(
                {
                    "filename": filename,
                    "status": "Failed",
                    "message": str(exc),
                    "invoice": None,
                    "findings": [],
                }
            )

    if on_progress is not None and total:
        on_progress(total, total, "Batch complete")
    return outcomes