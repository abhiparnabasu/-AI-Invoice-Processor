import json
import sys
from pathlib import Path

from pydantic import ValidationError

from validator import validate_invoice
from vision_extractor import extract_invoice_fields


def process_invoice(file_path: str) -> dict:
    """Run one invoice through the full pipeline and return the validated result."""
    print(f"[1/3] Reading '{file_path}' and calling the Vision Model API...")
    raw_data = extract_invoice_fields(file_path)

    print("[2/3] Validating the response against the Invoice schema...")
    try:
        invoice = validate_invoice(raw_data)
    except ValidationError as exc:
        print("\nValidation FAILED - the model's output didn't match what was expected:")
        print(exc)
        raise

    print("[3/3] Done - output is validated and safe to use downstream.\n")
    return invoice.model_dump()


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")

    if len(sys.argv) != 2:
        print("Usage: python main.py <path-to-invoice.pdf|.png|.jpg>")
        sys.exit(1)

    file_path = sys.argv[1]
    if not Path(file_path).exists():
        print(f"File not found: {file_path}")
        sys.exit(1)

    try:
        result = process_invoice(file_path)
    except ValidationError:
        sys.exit(1)
    except RuntimeError as exc:
        print(f"\nInvoice processing failed: {exc}", file=sys.stderr)
        sys.exit(1)

    print(json.dumps(result, indent=2, ensure_ascii=False))

    out_path = Path(file_path).with_suffix(".json")
    out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved validated output to {out_path}")


if __name__ == "__main__":
    main()
    