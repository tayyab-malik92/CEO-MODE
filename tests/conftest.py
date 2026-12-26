import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture(autouse=True)
def isolated_env(tmp_path, monkeypatch):
    """Every test gets its own SQLite file and runs without a Groq key (demo mode)."""
    monkeypatch.setenv("CEO_MODE_DB", str(tmp_path / "test.db"))
    monkeypatch.setenv("GROQ_API_KEY", "")
    from services import ai_service
    ai_service.reset_model_error()
    yield
