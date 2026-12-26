"""Central configuration. All secrets come from environment variables (.env)."""
from __future__ import annotations

import logging
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

logging.basicConfig(
    level=os.getenv("CEO_MODE_LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

APP_NAME = "CEO MODE"
TAGLINE = "YOUR AMBITION. YOUR COMPANY. YOUR DECISIONS."


def db_path() -> str:
    """Resolved at call time so tests can point to a temporary database."""
    return os.getenv("CEO_MODE_DB", str(BASE_DIR / "data" / "ceo_mode.db"))


def groq_api_key() -> str:
    return os.getenv("GROQ_API_KEY", "").strip()


def groq_model() -> str:
    return os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip() or "llama-3.3-70b-versatile"


def agent_timeout() -> float:
    try:
        return max(3.0, float(os.getenv("AGENT_TIMEOUT_SECONDS", "25")))
    except ValueError:
        return 25.0
