"""Levels, XP, missions and achievements. XP comes only from measurable milestones."""
from __future__ import annotations

from typing import Callable

from pydantic import BaseModel

from engine import assumptions as A

LEVELS = [
    (0, "Aspiring Founder"),
    (150, "Startup Operator"),
    (350, "Growth Leader"),
    (600, "Strategic CEO"),
    (900, "Boardroom Ready"),
]


class Mission(BaseModel):
    key: str
    title: str
    description: str
    xp: int
    icon: str


MISSIONS: list[Mission] = [
    Mission(key="survive_month", title="Survive the first month",
            description="Complete month 1 without running out of cash.", xp=100, icon="flag"),
    Mission(key="first_investment", title="Make your first strategic investment",
            description="Approve a decision that invests cash in marketing, product or people.", xp=100,
            icon="trending-up"),
    Mission(key="healthy_runway", title="Maintain healthy runway",
            description="End a month with 6+ months of runway (or cash-flow positive) after 2 decisions.", xp=150,
            icon="shield"),
    Mission(key="resolve_crisis", title="Resolve a business crisis",
            description="Lead the company through a Crisis Room event.", xp=150, icon="alert-triangle"),
    Mission(key="investor_pitch", title="Complete an investor pitch",
            description="Pitch the simulated investor and receive an evaluation.", xp=100, icon="presentation"),
    Mission(key="retention", title="Improve customer retention",
            description=f"Reduce monthly churn below {A.BASE_CHURN:.0%}.", xp=150, icon="heart"),
    Mission(key="profitable", title="Reach cash-flow positive",
            description="Revenue covers monthly expenses.", xp=200, icon="award"),
]
MISSION_BY_KEY = {m.key: m for m in MISSIONS}


def level_for(xp: int) -> dict:
    idx = 0
    for i, (threshold, _) in enumerate(LEVELS):
        if xp >= threshold:
            idx = i
    name = LEVELS[idx][1]
    cur = LEVELS[idx][0]
    nxt = LEVELS[idx + 1][0] if idx + 1 < len(LEVELS) else None
    progress = 1.0 if nxt is None else (xp - cur) / (nxt - cur)
    return {"index": idx + 1, "name": name, "xp": xp, "next_threshold": nxt,
            "next_name": LEVELS[idx + 1][1] if nxt else None, "progress": round(progress, 3)}


def evaluate_missions(state, decisions: list[dict], pitches: int) -> set[str]:
    """Return mission keys whose conditions are currently met. `state` is the latest CompanyState."""
    done: set[str] = set()
    if state.month >= 2 and state.status != "INSOLVENT":
        done.add("survive_month")
    invest_cats = {"marketing", "product", "hiring", "partnership"}
    if any(d["params"].get("category") in invest_cats and d["params"].get("immediate_cost", 0) > 0
           for d in decisions):
        done.add("first_investment")
    if len(decisions) >= 2 and (state.runway is None or state.runway >= 6) and state.status != "INSOLVENT":
        done.add("healthy_runway")
    if any(d["kind"] == "crisis" for d in decisions):
        done.add("resolve_crisis")
    if pitches > 0:
        done.add("investor_pitch")
    if decisions and state.churn_rate < A.BASE_CHURN - 1e-9:
        done.add("retention")
    if decisions and state.net_burn <= 0 and state.cash > 0:
        done.add("profitable")
    return done


def mission_progress(state, decisions: list[dict], pitches: int) -> dict[str, float]:
    """0..1 progress for each mission, for the progress bars."""
    p: dict[str, float] = {}
    p["survive_month"] = 1.0 if state.month >= 2 and state.status != "INSOLVENT" else 0.0
    p["first_investment"] = 1.0 if "first_investment" in evaluate_missions(state, decisions, pitches) else 0.0
    rw = 99 if state.runway is None else state.runway
    p["healthy_runway"] = min(1.0, 0.5 * min(1, len(decisions) / 2) + 0.5 * min(1, rw / 6))
    p["resolve_crisis"] = 1.0 if any(d["kind"] == "crisis" for d in decisions) else 0.0
    p["investor_pitch"] = 1.0 if pitches else 0.0
    p["retention"] = 1.0 if decisions and state.churn_rate < A.BASE_CHURN else max(
        0.0, min(0.95, (A.MAX_CHURN - state.churn_rate) / (A.MAX_CHURN - A.BASE_CHURN) * 0.9))
    p["profitable"] = 1.0 if decisions and state.net_burn <= 0 else max(
        0.0, min(0.99, state.revenue / max(1.0, state.expenses)))
    return p
