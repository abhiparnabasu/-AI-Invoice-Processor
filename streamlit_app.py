"""Streamlit interface for uploading and processing invoices."""

import base64
import csv
import io
import json
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from pydantic import ValidationError

from batch_processor import process_invoice_batch
from invoice_audit import audit_invoice
from invoice_store import DuplicateInvoiceError, InvoiceStore

st.set_page_config(page_title="Invoice Processor", page_icon="🧾")
st.markdown(
    """
    <style>
    .invoice-hero {
        position: relative;
        overflow: hidden;
        isolation: isolate;
        padding: 2rem 2.25rem;
        margin: 0 0 1.75rem;
        border: 1px solid rgba(175, 190, 255, 0.3);
        border-radius: 1.25rem;
        background:
            radial-gradient(ellipse at 10% 0%, rgba(32, 214, 200, 0.28), transparent 42%),
            radial-gradient(ellipse at 95% 100%, rgba(176, 75, 255, 0.34), transparent 46%),
            linear-gradient(120deg, #101b3b, #25205a 52%, #152e55);
        box-shadow: 0 18px 48px rgba(35, 40, 100, 0.2);
        color: #fff;
    }
    .invoice-hero::before {
        position: absolute;
        z-index: -1;
        inset: -60%;
        content: "";
        background: conic-gradient(
            from 0deg,
            transparent 0deg,
            rgba(61, 221, 213, 0.2) 65deg,
            transparent 125deg,
            rgba(189, 111, 255, 0.22) 220deg,
            transparent 290deg
        );
        animation: invoice-aurora 16s linear infinite;
    }
    .invoice-hero::after {
        position: absolute;
        z-index: 1;
        right: 0;
        bottom: 0;
        left: 0;
        height: 4px;
        content: "";
        background: linear-gradient(90deg, #29e0cf, #6b9dff, #d278ff, #ff78b9, #29e0cf);
        background-size: 250% 100%;
        animation: invoice-scan 4s linear infinite;
    }
    .invoice-hero-content {
        position: relative;
        z-index: 2;
    }
    .invoice-hero-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.35rem 0.7rem;
        border: 1px solid rgba(255, 255, 255, 0.23);
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.1);
        color: #d9eaff;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        backdrop-filter: blur(8px);
    }
    .invoice-hero-dot {
        width: 0.5rem;
        height: 0.5rem;
        border-radius: 50%;
        background: #54f3c1;
        box-shadow: 0 0 12px rgba(84, 243, 193, 0.9);
        animation: invoice-pulse 1.8s ease-in-out infinite;
    }
    .invoice-hero-title {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        margin-top: 1rem;
    }
    .invoice-hero-icon {
        display: inline-block;
        filter: drop-shadow(0 0 15px rgba(101, 218, 255, 0.7));
        animation: invoice-float 3s ease-in-out infinite;
    }
    .invoice-hero-title h1 {
        margin: 0;
        font-size: clamp(1.8rem, 4vw, 2.5rem);
        letter-spacing: -0.035em;
    }
    .invoice-hero p {
        margin: 0.65rem 0 0;
        color: rgba(240, 245, 255, 0.82);
        font-size: 1rem;
    }
    .invoice-float-object {
        position: absolute;
        z-index: 1;
        pointer-events: none;
    }
    .invoice-float-doc {
        top: 28%;
        right: 23%;
        width: 3.1rem;
        height: 3.8rem;
        border: 1px solid rgba(255, 255, 255, 0.75);
        border-radius: 0.55rem;
        background:
            linear-gradient(#647eea, #647eea) 0.6rem 1.05rem / 1.45rem 2px no-repeat,
            linear-gradient(#b8c2f0, #b8c2f0) 0.6rem 1.55rem / 1.9rem 2px no-repeat,
            linear-gradient(#b8c2f0, #b8c2f0) 0.6rem 2.05rem / 1.55rem 2px no-repeat,
            linear-gradient(#d7dcf4, #d7dcf4) 0.6rem 2.55rem / 1.85rem 2px no-repeat,
            rgba(255, 255, 255, 0.94);
        box-shadow: 0 10px 24px rgba(8, 15, 45, 0.25);
        transform: rotate(9deg);
        animation: invoice-doc-bob 5s ease-in-out infinite;
    }
    .invoice-float-coin {
        top: 23%;
        right: 9%;
        display: grid;
        width: 2.65rem;
        aspect-ratio: 1;
        place-items: center;
        border: 1px solid rgba(255, 238, 179, 0.9);
        border-radius: 50%;
        background: linear-gradient(145deg, #fff1a8, #ffbd52 58%, #e8872c);
        box-shadow: 0 7px 22px rgba(252, 177, 64, 0.32), inset 0 0 0 3px rgba(255, 255, 255, 0.25);
        color: #774416;
        font-size: 1.2rem;
        font-weight: 800;
        animation: invoice-coin-bob 4.2s ease-in-out infinite;
    }
    .invoice-float-check {
        top: 65%;
        right: 15%;
        display: grid;
        width: 2.15rem;
        aspect-ratio: 1;
        place-items: center;
        border: 1px solid rgba(184, 255, 224, 0.8);
        border-radius: 50%;
        background: linear-gradient(145deg, #66f0c3, #19b981);
        box-shadow: 0 6px 20px rgba(35, 231, 173, 0.35);
        color: #063e32;
        font-size: 1.2rem;
        font-weight: 900;
        animation: invoice-check-bob 3.6s ease-in-out infinite;
    }
    .invoice-float-spark {
        top: 23%;
        right: 31%;
        color: #d3cbff;
        font-size: 1.3rem;
        text-shadow: 0 0 12px rgba(201, 188, 255, 0.9);
        animation: invoice-sparkle 2.4s ease-in-out infinite;
    }
    .invoice-float-spark-two {
        top: 70%;
        right: 29%;
        color: #88f7e9;
        animation-delay: 1.1s;
    }
    div[data-testid="stFileUploader"] section {
        border: 1px dashed rgba(119, 133, 255, 0.65);
        border-radius: 1rem;
        background: linear-gradient(120deg, rgba(49, 181, 190, 0.06), rgba(161, 98, 220, 0.08));
        transition: border-color 180ms ease, box-shadow 180ms ease, transform 180ms ease;
    }
    div[data-testid="stFileUploader"] section:hover {
        transform: translateY(-2px);
        border-color: #8d78ff;
        box-shadow: 0 8px 26px rgba(104, 104, 220, 0.16);
    }
    div[data-testid="stBaseButton-primary"] button {
        border: 0;
        background: linear-gradient(100deg, #3867e8, #884fe0 55%, #c24da4);
        box-shadow: 0 5px 18px rgba(104, 80, 225, 0.28);
        transition: transform 180ms ease, box-shadow 180ms ease;
    }
    div[data-testid="stBaseButton-primary"] button:hover {
        transform: translateY(-2px);
        box-shadow: 0 9px 24px rgba(146, 81, 225, 0.4);
    }
    @keyframes invoice-aurora {
        to { transform: rotate(360deg); }
    }
    @keyframes invoice-scan {
        from { background-position: 100% 0; }
        to { background-position: -100% 0; }
    }
    @keyframes invoice-float {
        0%, 100% { transform: translateY(0); }
        50% { transform: translateY(-7px) rotate(-4deg); }
    }
    @keyframes invoice-pulse {
        0%, 100% { opacity: 1; transform: scale(1); }
        50% { opacity: 0.55; transform: scale(0.78); }
    }
    @keyframes invoice-doc-bob {
        0%, 100% { transform: translateY(0) rotate(9deg); }
        50% { transform: translateY(-9px) rotate(4deg); }
    }
    @keyframes invoice-coin-bob {
        0%, 100% { transform: translateY(0) rotate(0deg); }
        50% { transform: translateY(-12px) rotate(12deg); }
    }
    @keyframes invoice-check-bob {
        0%, 100% { transform: translateY(0) scale(1); }
        50% { transform: translateY(-7px) scale(1.08); }
    }
    @keyframes invoice-sparkle {
        0%, 100% { opacity: 0.35; transform: scale(0.7) rotate(0deg); }
        50% { opacity: 1; transform: scale(1.15) rotate(45deg); }
    }
    @media (max-width: 640px) {
        .invoice-float-object {
            display: none;
        }
    }
    @media (prefers-reduced-motion: reduce) {
        .invoice-hero::before,
        .invoice-hero::after,
        .invoice-hero-icon,
        .invoice-hero-dot,
        .invoice-float-object {
            animation: none;
        }
        div[data-testid="stFileUploader"] section,
        div[data-testid="stBaseButton-primary"] button {
            transition: none;
        }
    }
    </style>
    <div class="invoice-hero">
        <span class="invoice-float-object invoice-float-doc" aria-hidden="true"></span>
        <span class="invoice-float-object invoice-float-coin" aria-hidden="true">$</span>
        <span class="invoice-float-object invoice-float-check" aria-hidden="true">✓</span>
        <span class="invoice-float-object invoice-float-spark" aria-hidden="true">✦</span>
        <span class="invoice-float-object invoice-float-spark invoice-float-spark-two" aria-hidden="true">✧</span>
        <div class="invoice-hero-content">
            <div class="invoice-hero-badge"><span class="invoice-hero-dot" aria-hidden="true"></span>AI invoice workflow</div>
            <div class="invoice-hero-title">
                <span class="invoice-hero-icon" aria-hidden="true">🧾</span>
                <h1>Invoice Processor</h1>
            </div>
            <p>Turn invoice files into clear, validated data in seconds.</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
        """
        <style>
        :root {
                --invoice-green: #087f68;
                --invoice-green-dark: #075e50;
                --invoice-coral: #f0875d;
                --invoice-ink: #172a2d;
        }
        main .block-container {
                max-width: 1240px;
                padding-top: 2rem;
                padding-bottom: 4rem;
        }
        .invoice-hero {
                padding: 2rem 2.25rem;
                border: 1px solid rgba(151, 235, 208, 0.3);
                border-radius: 12px;
                background:
                        linear-gradient(115deg, rgba(7, 42, 48, 0.96), rgba(8, 91, 77, 0.92) 58%, rgba(14, 67, 87, 0.96)),
                        repeating-linear-gradient(135deg, transparent 0 18px, rgba(255,255,255,0.06) 18px 19px);
                box-shadow: 0 14px 38px rgba(4, 44, 44, 0.18);
        }
        .invoice-hero::before {
                inset: 0;
                background: repeating-linear-gradient(135deg, transparent 0 28px, rgba(255,255,255,0.035) 28px 29px);
                animation: none;
        }
        .invoice-hero::after {
                height: 3px;
                background: linear-gradient(90deg, #51d6b1, #ffae72, #7ec9e8);
                background-size: 100% 100%;
                animation: none;
        }
        .invoice-hero-title h1 {
                letter-spacing: 0;
        }
        .invoice-hero-icon {
                filter: none;
        }
        .invoice-hero-badge {
                border-radius: 6px;
                letter-spacing: 0.08em;
        }
        div[data-testid="stFileUploader"] section {
                min-height: 150px;
                border: 1px dashed rgba(8, 127, 104, 0.58);
                border-radius: 10px;
                background: linear-gradient(120deg, rgba(31, 188, 145, 0.07), rgba(240, 135, 93, 0.06));
        }
        div[data-testid="stFileUploader"] section:hover {
                transform: translateY(-2px);
                border-color: var(--invoice-green);
                box-shadow: 0 8px 24px rgba(8, 127, 104, 0.13);
        }
        div[data-testid="stBaseButton-primary"] button {
                border: 1px solid var(--invoice-green);
                border-radius: 7px;
                background: var(--invoice-green);
                box-shadow: 0 4px 12px rgba(8, 127, 104, 0.2);
        }
        div[data-testid="stBaseButton-primary"] button:hover {
                border-color: var(--invoice-green-dark);
                background: var(--invoice-green-dark);
                box-shadow: 0 7px 18px rgba(8, 127, 104, 0.25);
        }
        [data-testid="stDataFrame"] {
                overflow: hidden;
                border: 1px solid rgba(117, 143, 137, 0.25);
                border-radius: 9px;
        }
        [data-testid="stAlert"] {
                border-radius: 8px;
        }
        @media (max-width: 640px) {
                main .block-container {
                        padding: 1rem 0.8rem 2rem;
                }
                .invoice-hero {
                        padding: 1.4rem 1.2rem;
                }
                .invoice-hero-title {
                        gap: 0.5rem;
                }
                .invoice-hero-title h1 {
                        font-size: 1.8rem;
                }
        }
        @media (prefers-reduced-motion: reduce) {
                * {
                        scroll-behavior: auto !important;
                        animation-duration: 0.01ms !important;
                        animation-iteration-count: 1 !important;
                        transition-duration: 0.01ms !important;
                }
        }
        </style>
        """,
        unsafe_allow_html=True,
)


def render_spending_chart(records: list[dict]) -> None:
        """Render an interactive, client-side vendor spend chart."""
        payload = base64.b64encode(json.dumps(records).encode("utf-8")).decode("ascii")
        markup = """
        <section class="chart-shell" aria-label="Spending by vendor">
            <header class="chart-header">
                <div>
                    <p class="eyebrow">SPENDING OVERVIEW</p>
                    <h2>Largest vendors</h2>
                </div>
                <div class="chart-controls">
                    <label for="vendor-search">Vendor</label>
                    <input id="vendor-search" type="search" placeholder="Filter vendors" autocomplete="off">
                    <label class="sr-only" for="currency-filter">Currency</label>
                    <select id="currency-filter" aria-label="Filter by currency"></select>
                </div>
            </header>
            <div id="spend-list" class="spend-list" aria-live="polite"></div>
        </section>
        <style>
            * { box-sizing: border-box; }
            body { margin: 0; color: #172a2d; font: 14px/1.45 "Segoe UI", sans-serif; }
            .chart-shell { padding: 18px 20px; border: 1px solid #dce5e1; border-radius: 10px; background: #f7faf8; }
            .chart-header { display: flex; align-items: end; justify-content: space-between; gap: 16px; margin-bottom: 14px; }
            .eyebrow { margin: 0 0 3px; color: #087f68; font-size: 10px; font-weight: 800; letter-spacing: 1px; }
            h2 { margin: 0; font-size: 19px; line-height: 1.2; }
            .chart-controls { display: flex; align-items: center; gap: 8px; }
            .chart-controls label { color: #4a605d; font-size: 12px; }
            input, select { height: 34px; border: 1px solid #cbd9d4; border-radius: 6px; background: #fff; color: #172a2d; font: inherit; }
            input { width: 145px; padding: 0 9px; }
            select { padding: 0 26px 0 9px; }
            input:focus, select:focus { outline: 3px solid rgba(8, 127, 104, 0.2); border-color: #087f68; }
            .spend-list { display: grid; gap: 9px; }
            .spend-row { display: grid; grid-template-columns: minmax(110px, 190px) 1fr minmax(82px, auto); align-items: center; gap: 12px; min-height: 28px; }
            .vendor-name { overflow: hidden; color: #344b47; font-size: 12px; text-overflow: ellipsis; white-space: nowrap; }
            .bar-track { height: 10px; overflow: hidden; border-radius: 999px; background: #e3ebe7; }
            .bar-fill { width: 0; height: 100%; border-radius: inherit; background: linear-gradient(90deg, #09846c, #3dbd91 70%, #f0a16e); transition: width 700ms cubic-bezier(.2,.8,.2,1); }
            .spend-value { color: #172a2d; font-size: 12px; font-variant-numeric: tabular-nums; text-align: right; white-space: nowrap; }
            .empty-state { padding: 22px 4px; color: #60736e; text-align: center; }
            .sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; }
            @media (max-width: 600px) {
                .chart-shell { padding: 14px 12px; }
                .chart-header { align-items: stretch; flex-direction: column; }
                .chart-controls { flex-wrap: wrap; }
                .chart-controls input { flex: 1; min-width: 120px; }
                .spend-row { grid-template-columns: minmax(75px, 112px) 1fr auto; gap: 7px; }
                .vendor-name, .spend-value { font-size: 11px; }
            }
        </style>
        <script>
            const encoded = "__PAYLOAD__";
            const bytes = Uint8Array.from(atob(encoded), character => character.charCodeAt(0));
            const records = JSON.parse(new TextDecoder().decode(bytes));
            const currencyFilter = document.getElementById("currency-filter");
            const searchInput = document.getElementById("vendor-search");
            const list = document.getElementById("spend-list");
            const currencies = [...new Set(records.map(record => record.Currency))].sort();
            for (const currency of currencies) {
                const option = document.createElement("option");
                option.value = currency;
                option.textContent = currency;
                currencyFilter.append(option);
            }
            function formatAmount(value, currency) {
                try {
                    return new Intl.NumberFormat(undefined, {
                        style: "currency", currency, maximumFractionDigits: 2
                    }).format(value);
                } catch {
                    return `${value.toLocaleString(undefined, { maximumFractionDigits: 2 })} ${currency}`;
                }
            }
            function render() {
                const query = searchInput.value.trim().toLocaleLowerCase();
                const visible = records
                    .filter(record => record.Currency === currencyFilter.value && record.Vendor.toLocaleLowerCase().includes(query))
                    .sort((left, right) => right.Total - left.Total)
                    .slice(0, 10);
                list.replaceChildren();
                if (!visible.length) {
                    const empty = document.createElement("p");
                    empty.className = "empty-state";
                    empty.textContent = "No vendors match this filter.";
                    list.append(empty);
                    return;
                }
                const maximum = Math.max(...visible.map(record => record.Total), 0);
                for (const record of visible) {
                    const row = document.createElement("div");
                    row.className = "spend-row";
                    const vendor = document.createElement("span");
                    vendor.className = "vendor-name";
                    vendor.textContent = record.Vendor;
                    const track = document.createElement("div");
                    track.className = "bar-track";
                    track.setAttribute("role", "img");
                    track.setAttribute("aria-label", `${record.Vendor}: ${formatAmount(record.Total, record.Currency)}`);
                    const fill = document.createElement("div");
                    fill.className = "bar-fill";
                    fill.style.width = `${maximum > 0 ? record.Total / maximum * 100 : 0}%`;
                    track.append(fill);
                    const value = document.createElement("span");
                    value.className = "spend-value";
                    value.textContent = formatAmount(record.Total, record.Currency);
                    row.append(vendor, track, value);
                    list.append(row);
                }
            }
            currencyFilter.addEventListener("change", render);
            searchInput.addEventListener("input", render);
            render();
        </script>
        """.replace("__PAYLOAD__", payload)
        components.html(markup, height=420, scrolling=False)

store = InvoiceStore()

uploaded_files = st.file_uploader(
    "Choose invoice files",
    type=["pdf", "png", "jpg", "jpeg", "webp"],
    accept_multiple_files=True,
)

if uploaded_files:
    st.caption(f"{len(uploaded_files)} file(s) selected")

if uploaded_files and st.button(f"Process {len(uploaded_files)} invoice(s)", type="primary"):
    from main import process_invoice

    progress = st.progress(0, text="Preparing batch")

    def update_progress(completed: int, total: int, filename: str) -> None:
        progress.progress(
            completed / total if total else 1.0,
            text=f"{filename} ({completed}/{total})",
        )

    with st.spinner("Processing invoices in sequence..."):
        outcomes = process_invoice_batch(
            uploaded_files,
            store,
            process_invoice,
            on_progress=update_progress,
        )

    counts = {
        status: sum(outcome["status"] == status for outcome in outcomes)
        for status in ("Processed", "Needs review", "Duplicate", "Failed")
    }
    batch_message = (
        f"Batch complete: {counts['Processed']} processed, "
        f"{counts['Needs review']} flagged, {counts['Duplicate']} duplicate, "
        f"{counts['Failed']} failed."
    )
    if counts["Needs review"] or counts["Failed"]:
        st.warning(batch_message)
    else:
        st.success(batch_message)

    st.dataframe(
        [
            {
                "File": outcome["filename"],
                "Status": outcome["status"],
                "Vendor": (outcome["invoice"] or {}).get("vendor_name", ""),
                "Invoice number": (outcome["invoice"] or {}).get("invoice_number", ""),
                "Total": (outcome["invoice"] or {}).get("total_amount", ""),
                "Currency": (outcome["invoice"] or {}).get("currency", ""),
                "Notes": "; ".join(outcome["findings"]) or outcome["message"],
            }
            for outcome in outcomes
        ],
        hide_index=True,
        use_container_width=True,
    )

    csv_buffer = io.StringIO(newline="")
    csv_writer = csv.DictWriter(
        csv_buffer,
        fieldnames=["File", "Status", "Vendor", "Invoice number", "Date", "Total", "Currency", "Notes"],
    )
    csv_writer.writeheader()
    for outcome in outcomes:
        invoice = outcome["invoice"] or {}
        csv_writer.writerow(
            {
                "File": outcome["filename"],
                "Status": outcome["status"],
                "Vendor": invoice.get("vendor_name", ""),
                "Invoice number": invoice.get("invoice_number", ""),
                "Date": invoice.get("invoice_date", ""),
                "Total": invoice.get("total_amount", ""),
                "Currency": invoice.get("currency", ""),
                "Notes": "; ".join(outcome["findings"]) or outcome["message"],
            }
        )
    st.download_button(
        "Download batch CSV",
        data=csv_buffer.getvalue().encode("utf-8-sig"),
        file_name="invoice_batch.csv",
        mime="text/csv",
    )

    for outcome in outcomes:
        with st.expander(f"{outcome['status']} · {outcome['filename']}"):
            st.write(outcome["message"])
            for finding in outcome["findings"]:
                st.warning(finding)
            if outcome["invoice"] is not None:
                st.json(outcome["invoice"])
                st.download_button(
                    "Download invoice JSON",
                    data=json.dumps(outcome["invoice"], indent=2, ensure_ascii=False),
                    file_name=f"{Path(outcome['filename']).stem}.json",
                    mime="application/json",
                    key=f"download-{outcome['filename']}-{outcome['status']}",
                )

st.subheader("Spending summary")
summary = store.spending_summary()
if summary:
    render_spending_chart(summary)
    st.dataframe(summary, hide_index=True, use_container_width=True)
else:
    st.caption("Processed invoices will appear here.")

st.subheader("Invoice history")
history_search = st.text_input("Search vendor, invoice number, or filename")
history = store.list_invoices(history_search)
if history:
    st.dataframe(
        [
            {
                "Vendor": record["vendor_name"],
                "Invoice number": record["invoice_number"],
                "Date": record["invoice_date"] or "",
                "Total": record["total_amount"],
                "Currency": record["currency"],
                "Integrity": "Needs review" if audit_invoice(record["invoice"]) else "Checks passed",
                "File": record["filename"],
                "Processed": record["processed_at"],
            }
            for record in history
        ],
        hide_index=True,
        use_container_width=True,
    )
else:
    st.caption("No matching invoices.")
