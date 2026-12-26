"""Base executive agent: live Groq analysis with validated output, deterministic fallback."""
from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod

from pydantic import ValidationError

from agents.schemas import AgentAnalysis, AgentResponse, BoardContext
from services import ai_service

log = logging.getLogger(__name__)

OUTPUT_CONTRACT = """
Respond with a single JSON object and nothing else:
{
  "position": "SUPPORT" | "OPPOSE" | "CAUTION",
  "reasoning": "2-4 sentences in your own voice, citing specific numbers from the context",
  "main_risk": "one sentence naming the single biggest risk from your function's perspective",
  "recommendation": "one or two sentences: what the CEO should do",
  "confidence_score": integer 0-100,
  "key_question": "the one hard question you want the CEO to answer"
}
Rules: all figures are fictional simulation values. Use the numbers you are given, including the
engine projection; do not invent new financial results. You advise; the CEO decides. Disagree with the
CEO and with other executives whenever your function's evidence warrants it. Do not be agreeable by default.
"""


class ExecutiveAgent(ABC):
    key: str
    name: str
    title: str
    icon: str
    color: str
    personality: str
    criteria: list[str]
    system_prompt: str

    def full_system_prompt(self) -> str:
        crit = "\n".join(f"- {c}" for c in self.criteria)
        return f"{self.system_prompt}\n\nYour evaluation criteria:\n{crit}\n{OUTPUT_CONTRACT}"

    def user_prompt(self, ctx: BoardContext) -> str:
        return ("Board meeting context (JSON):\n" + json.dumps(ctx.for_prompt(), indent=1, default=str)
                + f"\n\nGive your {self.title} assessment of the CEO's proposal.")

    @abstractmethod
    def demo_analysis(self, ctx: BoardContext) -> AgentAnalysis:
        """Deterministic, role-specific analysis used in demo mode and as fallback."""

    def _wrap(self, a: AgentAnalysis, source: str, error: str | None = None) -> AgentResponse:
        return AgentResponse(**a.model_dump(), agent_key=self.key, agent_name=self.name, role=self.title,
                             source=source, error=error)

    def analyze(self, ctx: BoardContext) -> AgentResponse:
        """Never raises. Live -> validated; any failure -> deterministic fallback for this agent only."""
        if ai_service.live_enabled():
            try:
                raw = ai_service.chat_json(self.full_system_prompt(), self.user_prompt(ctx), temperature=0.6)
                return self._wrap(AgentAnalysis.model_validate(raw), "LIVE")
            except ai_service.AIUnavailable as exc:
                log.warning("%s live call failed: %s", self.key, exc)
                return self._wrap(self.safe_demo(ctx), "FALLBACK", str(exc))
            except ValidationError as exc:
                log.warning("%s returned malformed output: %s", self.key, exc.errors()[:2])
                return self._wrap(self.safe_demo(ctx), "FALLBACK", "Malformed AI response")
            except Exception as exc:  # noqa: BLE001 - one agent must never break the board
                log.exception("%s unexpected failure", self.key)
                return self._wrap(self.safe_demo(ctx), "FALLBACK", type(exc).__name__)
        return self._wrap(self.safe_demo(ctx), "DEMO")

    def safe_demo(self, ctx: BoardContext) -> AgentAnalysis:
        try:
            return self.demo_analysis(ctx)
        except Exception:  # noqa: BLE001
            log.exception("%s demo analysis failed", self.key)
            return AgentAnalysis(position="CAUTION", reasoning="I could not complete a full analysis of this proposal.",
                                 main_risk="Insufficient analysis.", recommendation="Review the numbers before deciding.",
                                 confidence_score=30, key_question="What evidence supports this decision?")


# ---------------------------------------------------------------- shared helpers
def m(v: float) -> str:
    return f"${v:,.0f}"


def cost_share(ctx: BoardContext) -> float:
    return ctx.action.get("immediate_cost", 0) / max(1.0, ctx.cash)


def runway_after(ctx: BoardContext):
    return ctx.projection.get("runway_after")  # None = cash-flow positive


def runway_now(ctx: BoardContext):
    return ctx.projection.get("runway_before")


def fmt_rw(v) -> str:
    return "cash-flow positive" if v is None else f"{v:.1f} months"
