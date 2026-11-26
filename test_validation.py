"""
Proves the validation layer works, without spending any API credits.

This feeds schemas.Invoice two hand-written dicts: one that's a valid
invoice, and one that's missing a required field, the same way a blurry
scan or an unusual layout might cause the vision model to omit one.

Run with: python test_validation.py
"""

from pydantic import ValidationError

from schemas import Invoice

print("Test 1: well-formed data")
good_data = {
    "invoice_number": "INV-2026-001",
    "invoice_date": "15 Oct 2026",
    "vendor_name": "Acme Supplies",
    "customer_name": "Example College",
    "subtotal": 1000.0,
    "tax": 180.0,
    "total_amount": 1180.0,
    "currency": "INR",
}
invoice = Invoice.model_validate(good_data)
print("  PASSED ->", invoice.model_dump())

print("\nTest 2: missing required fields (vendor_name, total_amount)")
incomplete_data = {
    "invoice_number": "INV-2026-002",
    "invoice_date": "16 Oct 2026",
}
try:
    Invoice.model_validate(incomplete_data)
    print("  UNEXPECTEDLY PASSED — this should have been rejected")
except ValidationError as exc:
    print("  Correctly REJECTED:")
    for line in str(exc).splitlines():
        print("   ", line)

print("\nTest 3: wrong type (total_amount is text, not a number)")
wrong_type_data = {**good_data, "total_amount": "one thousand"}
try:
    Invoice.model_validate(wrong_type_data)
    print("  UNEXPECTEDLY PASSED — this should have been rejected")
except ValidationError as exc:
    print("  Correctly REJECTED:")
    for line in str(exc).splitlines():
        print("   ", line)
