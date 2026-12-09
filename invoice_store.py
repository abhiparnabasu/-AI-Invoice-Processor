"""Local SQLite storage for processed invoices and duplicate detection."""

import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DATABASE_PATH = Path(__file__).with_name("invoice_history.sqlite3")


class DuplicateInvoiceError(Exception):
    """Raised when an uploaded file or invoice identity already exists."""

    def __init__(self, reason: str, existing_invoice: dict[str, Any]):
        self.reason = reason
        self.existing_invoice = existing_invoice
        super().__init__(f"Duplicate invoice detected by {reason}.")


class InvoiceStore:
    """Persist validated invoices and provide local history queries."""

    def __init__(self, database_path: Path | str = DATABASE_PATH):
        self.database_path = Path(database_path)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.database_path)

    def _initialize(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS invoices (
                    id INTEGER PRIMARY KEY,
                    file_hash TEXT NOT NULL UNIQUE,
                    filename TEXT NOT NULL,
                    vendor_name TEXT NOT NULL,
                    invoice_number TEXT NOT NULL,
                    vendor_key TEXT,
                    invoice_key TEXT,
                    invoice_date TEXT,
                    total_amount REAL NOT NULL,
                    currency TEXT NOT NULL,
                    invoice_json TEXT NOT NULL,
                    processed_at TEXT NOT NULL,
                    UNIQUE (vendor_key, invoice_key)
                )
                """
            )

    @staticmethod
    def _normalize(value: str) -> str:
        return "".join(character for character in value.casefold() if character.isalnum())

    @staticmethod
    def _record(row: tuple[Any, ...] | None) -> dict[str, Any] | None:
        if row is None:
            return None
        return {
            "id": row[0],
            "file_hash": row[1],
            "filename": row[2],
            "vendor_name": row[3],
            "invoice_number": row[4],
            "invoice_date": row[5],
            "total_amount": row[6],
            "currency": row[7],
            "processed_at": row[8],
            "invoice": json.loads(row[9]),
        }

    @staticmethod
    def _select_columns() -> str:
        return "id, file_hash, filename, vendor_name, invoice_number, invoice_date, total_amount, currency, processed_at, invoice_json"

    def find_by_file_hash(self, file_hash: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute(
                f"SELECT {self._select_columns()} FROM invoices WHERE file_hash = ?",
                (file_hash,),
            ).fetchone()
        return self._record(row)

    def find_by_identity(self, vendor_name: str, invoice_number: str) -> dict[str, Any] | None:
        vendor_key = self._normalize(vendor_name)
        invoice_key = self._normalize(invoice_number)
        if not vendor_key or not invoice_key:
            return None
        with self._connect() as connection:
            row = connection.execute(
                f"SELECT {self._select_columns()} FROM invoices WHERE vendor_key = ? AND invoice_key = ?",
                (vendor_key, invoice_key),
            ).fetchone()
        return self._record(row)

    def add_invoice(
        self, file_hash: str, filename: str, invoice: dict[str, Any]
    ) -> None:
        vendor_name = str(invoice["vendor_name"])
        invoice_number = str(invoice["invoice_number"])
        vendor_key = self._normalize(vendor_name) or None
        invoice_key = self._normalize(invoice_number) or None
        with self._connect() as connection:
            exact_match = connection.execute(
                f"SELECT {self._select_columns()} FROM invoices WHERE file_hash = ?",
                (file_hash,),
            ).fetchone()
            if exact_match is not None:
                raise DuplicateInvoiceError("file contents", self._record(exact_match))

            if vendor_key and invoice_key:
                identity_match = connection.execute(
                    f"SELECT {self._select_columns()} FROM invoices WHERE vendor_key = ? AND invoice_key = ?",
                    (vendor_key, invoice_key),
                ).fetchone()
                if identity_match is not None:
                    raise DuplicateInvoiceError("vendor and invoice number", self._record(identity_match))

            connection.execute(
                """
                INSERT INTO invoices (
                    file_hash, filename, vendor_name, invoice_number, vendor_key,
                    invoice_key, invoice_date, total_amount, currency, invoice_json,
                    processed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    file_hash,
                    filename,
                    vendor_name,
                    invoice_number,
                    vendor_key,
                    invoice_key,
                    invoice.get("invoice_date"),
                    float(invoice["total_amount"]),
                    str(invoice.get("currency", "INR")),
                    json.dumps(invoice, ensure_ascii=False),
                    datetime.now(timezone.utc).isoformat(timespec="seconds"),
                ),
            )

    def list_invoices(self, search: str = "") -> list[dict[str, Any]]:
        query = self._select_columns()
        parameters: tuple[str, ...] = ()
        where = ""
        if search.strip():
            where = "WHERE vendor_name LIKE ? OR invoice_number LIKE ? OR filename LIKE ?"
            term = f"%{search.strip()}%"
            parameters = (term, term, term)
        with self._connect() as connection:
            rows = connection.execute(
                f"SELECT {query} FROM invoices {where} ORDER BY processed_at DESC, id DESC",
                parameters,
            ).fetchall()
        return [self._record(row) for row in rows]

    def spending_summary(self) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT vendor_name, currency, SUM(total_amount), COUNT(*)
                FROM invoices
                GROUP BY vendor_name, currency
                ORDER BY vendor_name COLLATE NOCASE, currency
                """
            ).fetchall()
        return [
            {
                "Vendor": vendor_name,
                "Currency": currency,
                "Total": total,
                "Invoices": count,
            }
            for vendor_name, currency, total, count in rows
        ]