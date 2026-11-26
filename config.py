"""Central configuration: loads the .env file and exposes Gemini settings."""

import os

from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY is not set. Add it to .env or set it in the environment."
    )

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
FALLBACK_MODEL_NAMES = (
    "gemini-3.5-flash",
    "gemini-3.7-flash",
    "gemini-flash-latest",
)
