"""Groq integration. The API key never leaves the Python process."""
from __future__ import annotations

import json
import logging
import re
import time
from dataclasses import dataclass, field
from typing import Optional

import config

log = logging.getLogger(__name__)


class AIUnavailable(RuntimeError):
    pass


@dataclass
class AIStatus:
    configured: bool
    model: str
    last_error: Optional[str] = None
    model_error: bool = False
    calls: int = 0
    failures: int = 0
    notes: list[str] = field(default_factory=list)

    @property
    def mode(self) -> str:
        return "LIVE" if self.configured and not self.model_error else "DEMO"


_status = AIStatus(configured=bool(config.groq_api_key()), model=config.groq_model())
_client = None


def status() -> AIStatus:
    _status.configured = bool(config.groq_api_key())
    _status.model = config.groq_model()
    return _status


def live_enabled() -> bool:
    return status().mode == "LIVE"


def _get_client():
    global _client
    if _client is None:
        try:
            from groq import Groq
        except ImportError as exc:  # pragma: no cover
            raise AIUnavailable("groq package is not installed") from exc
        _client = Groq(api_key=config.groq_api_key(), timeout=config.agent_timeout(), max_retries=0)
    return _client


def _extract_json(text: str) -> dict:
    text = (text or "").strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if not m:
            raise
        return json.loads(m.group(0))


def chat_json(system: str, user: str, temperature: float = 0.5, max_tokens: int = 700) -> dict:
    """One JSON-mode completion. Raises AIUnavailable on any failure (callers fall back)."""
    if not live_enabled():
        raise AIUnavailable(_status.last_error or "GROQ_API_KEY not configured")
    import groq

    client = _get_client()
    attempts = 2
    for attempt in range(attempts):
        try:
            _status.calls += 1
            resp = client.chat.completions.create(
                model=config.groq_model(),
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                temperature=temperature, max_tokens=max_tokens,
                response_format={"type": "json_object"},
            )
            return _extract_json(resp.choices[0].message.content)
        except groq.RateLimitError as exc:
            _status.failures += 1
            _status.last_error = "Groq rate limit reached"
            if attempt + 1 < attempts:
                time.sleep(1.5)
                continue
            raise AIUnavailable(_status.last_error) from exc
        except groq.NotFoundError as exc:
            _status.failures += 1
            _status.model_error = True
            _status.last_error = f"Model '{config.groq_model()}' is unavailable. Check GROQ_MODEL."
            raise AIUnavailable(_status.last_error) from exc
        except groq.AuthenticationError as exc:
            _status.failures += 1
            _status.model_error = True
            _status.last_error = "Groq rejected the API key. Check GROQ_API_KEY."
            raise AIUnavailable(_status.last_error) from exc
        except groq.BadRequestError as exc:
            _status.failures += 1
            msg = str(exc)
            if "model" in msg.lower() and ("not found" in msg.lower() or "decommissioned" in msg.lower()
                                           or "does not exist" in msg.lower()):
                _status.model_error = True
                _status.last_error = f"Model '{config.groq_model()}' is unavailable. Check GROQ_MODEL."
            else:
                _status.last_error = "Groq rejected the request"
            raise AIUnavailable(_status.last_error) from exc
        except (groq.APIConnectionError, groq.APITimeoutError) as exc:
            _status.failures += 1
            _status.last_error = "Could not reach Groq (connection or timeout)"
            raise AIUnavailable(_status.last_error) from exc
        except (groq.APIError, json.JSONDecodeError, KeyError, IndexError) as exc:
            _status.failures += 1
            _status.last_error = f"Groq response error: {type(exc).__name__}"
            raise AIUnavailable(_status.last_error) from exc
    raise AIUnavailable("Groq call failed")


def reset_model_error() -> None:
    """Allow a retry after the user fixes configuration."""
    global _client
    _status.model_error = False
    _status.last_error = None
    _client = None


def test_connection() -> tuple[bool, str]:
    if not config.groq_api_key():
        return False, "GROQ_API_KEY is not set. The app runs in deterministic demo mode."
    reset_model_error()
    try:
        out = chat_json("Reply with JSON only.", 'Return {"ok": true}.', temperature=0, max_tokens=20)
        return bool(out.get("ok", True)), f"Connected to Groq with model {config.groq_model()}."
    except AIUnavailable as exc:
        return False, str(exc)
