"""Load local configuration without exposing credentials."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_CSV = ROOT / "data" / "sales.csv"
MAX_CSV_BYTES = 100_000
DEFAULT_MODEL = "qwen/qwen3-coder-30b-a3b-instruct"


def load_config():
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
    key = os.getenv("NOVITA_API_KEY")
    if not key:
        raise RuntimeError("Set NOVITA_API_KEY in the tutorial's local .env file.")
    return key, os.getenv("NOVITA_MODEL", DEFAULT_MODEL)
