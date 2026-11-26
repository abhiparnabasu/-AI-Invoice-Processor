"""Streamlit interface for uploading and processing invoices."""

import json
import tempfile
from pathlib import Path

import streamlit as st
from pydantic import ValidationError

st.set_page_config(page_title="Invoice Processor", page_icon="🧾")
st.title("Invoice Processor")
st.write("Upload an invoice image or PDF to extract and validate its details.")

uploaded_file = st.file_uploader(
    "Choose an invoice",
    type=["pdf", "png", "jpg", "jpeg", "webp"],
)

if uploaded_file and st.button("Process invoice", type="primary"):
    temp_path = None
    try:
        suffix = Path(uploaded_file.name).suffix.lower()
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temp_file:
            temp_path = Path(temp_file.name)
            temp_file.write(uploaded_file.getvalue())

        with st.spinner("Extracting and validating invoice fields..."):
            from main import process_invoice

            result = process_invoice(str(temp_path))

        st.success("Invoice processed and validated.")
        st.json(result)
        st.download_button(
            "Download validated JSON",
            data=json.dumps(result, indent=2, ensure_ascii=False),
            file_name=f"{Path(uploaded_file.name).stem}.json",
            mime="application/json",
        )
    except ValidationError as exc:
        st.error("Invoice fields did not pass validation.")
        st.code(str(exc))
    except (RuntimeError, OSError, json.JSONDecodeError) as exc:
        st.error(f"Invoice processing failed: {exc}")
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
