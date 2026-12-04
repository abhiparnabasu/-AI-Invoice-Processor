"""Streamlit interface for uploading and processing invoices."""

import json
import tempfile
from pathlib import Path

import streamlit as st
from pydantic import ValidationError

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
    .invoice-orb {
        position: absolute;
        z-index: 0;
        width: 9rem;
        aspect-ratio: 1;
        border-radius: 50%;
        filter: blur(1px);
        pointer-events: none;
    }
    .invoice-orb-one {
        top: -4rem;
        right: 18%;
        background: radial-gradient(circle at 35% 35%, rgba(68, 242, 222, 0.45), rgba(68, 242, 222, 0));
        animation: invoice-drift-one 8s ease-in-out infinite alternate;
    }
    .invoice-orb-two {
        right: -2rem;
        bottom: -5rem;
        width: 13rem;
        background: radial-gradient(circle at 40% 40%, rgba(211, 101, 255, 0.42), rgba(211, 101, 255, 0));
        animation: invoice-drift-two 10s ease-in-out infinite alternate;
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
    @keyframes invoice-drift-one {
        to { transform: translate(2rem, 1.5rem) scale(1.18); }
    }
    @keyframes invoice-drift-two {
        to { transform: translate(-1.5rem, -1rem) scale(1.12); }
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
        .invoice-orb-one,
        .invoice-orb-two,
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
        <span class="invoice-orb invoice-orb-one" aria-hidden="true"></span>
        <span class="invoice-orb invoice-orb-two" aria-hidden="true"></span>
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
