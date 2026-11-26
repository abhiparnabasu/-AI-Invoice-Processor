"""Vision extraction stage using the Gemini API."""

import base64
import json
import time
from typing import Any, Dict

import requests

from config import API_KEY, FALLBACK_MODEL_NAMES, MODEL_NAME
from pdf_utils import file_to_images

EXTRACTION_PROMPT = (
    "This is a scanned invoice, possibly spanning multiple pages. "
    "Extract the fields defined in the record_invoice tool. "
    "If a field is not present anywhere on the invoice, omit it rather than "
    "guessing a value."
)


def _invoice_schema() -> Dict[str, Any]:
    """Build a Gemini-compatible flat invoice JSON schema."""
    optional_number = {"type": "number"}
    optional_string = {"type": "string"}
    line_item = {
        "type": "object",
        "properties": {
            "description": {"type": "string"},
            "quantity": optional_number,
            "unit_price": optional_number,
            "amount": optional_number,
        },
        "required": ["description"],
    }
    return {
        "type": "object",
        "properties": {
            "invoice_number": {"type": "string"},
            "invoice_date": optional_string,
            "vendor_name": {"type": "string"},
            "customer_name": optional_string,
            "subtotal": optional_number,
            "tax": optional_number,
            "total_amount": {"type": "number"},
            "currency": {"type": "string"},
            "line_items": {
                "type": "array",
                "items": line_item,
            },
        },
        "required": ["invoice_number", "vendor_name", "total_amount"],
    }


def extract_invoice_fields(file_path: str) -> Dict[str, Any]:
    """Send an invoice file to the Vision Model API and return its raw, unvalidated answer.

    This is deliberately a plain dict, not yet an Invoice — validator.py is
    the stage responsible for deciding whether this data can be trusted.
    """
    page_images = file_to_images(file_path)

    parts = [
        {
            "inline_data": {
                "mime_type": "image/png",
                "data": base64.standard_b64encode(png_bytes).decode("utf-8"),
            }
        }
        for png_bytes in page_images
    ]
    parts.append({"text": EXTRACTION_PROMPT})

    response = None
    last_error = "No Gemini models were configured."
    model_names = dict.fromkeys((MODEL_NAME, *FALLBACK_MODEL_NAMES))
    for model_name in model_names:
        endpoint = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model_name}:generateContent"
        )
        for attempt in range(2):
            try:
                candidate_response = requests.post(
                    endpoint,
                    headers={
                        "x-goog-api-key": API_KEY,
                        "Content-Type": "application/json",
                    },
                    json={
                        "contents": [{"parts": parts}],
                        "generationConfig": {
                            "responseMimeType": "application/json",
                            "responseSchema": _invoice_schema(),
                        },
                    },
                    timeout=180,
                )
            except requests.RequestException as exc:
                last_error = f"{model_name} network request failed: {exc}"
                if attempt == 0:
                    time.sleep(1)
                    continue
                break

            if candidate_response.status_code not in (404, 429, 503):
                try:
                    candidate_response.raise_for_status()
                except requests.HTTPError as exc:
                    raise RuntimeError(
                        f"Gemini API request failed "
                        f"({candidate_response.status_code}): "
                        f"{candidate_response.text}"
                    ) from exc
                response = candidate_response
                break

            last_error = (
                f"{model_name} returned HTTP {candidate_response.status_code}: "
                f"{candidate_response.text}"
            )
            if candidate_response.status_code in (429, 503) and attempt == 0:
                time.sleep(1)

        if response is not None:
            break

    if response is None:
        raise RuntimeError(
            "All configured Gemini models failed. Last error: " + last_error
        )

    payload = response.json()
    candidates = payload.get("candidates") or []
    if not candidates:
        raise RuntimeError("Gemini did not return extracted invoice data.")

    text = candidates[0]["content"]["parts"][0]["text"]
    return json.loads(text)
