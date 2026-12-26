"""Multi-agent boardroom orchestration.

Workflow: proposal -> structured context -> concurrent independent analyses -> Pydantic validation ->
synthesis (no forced consensus) -> CEO decides -> Python engine applies -> post-decision review.
"""
from __future__ import annotations

import logging
import re
import uuid
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout, wait
from typing import Optional

from pydantic import BaseModel, ValidationError

import config
from agents.base_agent import ExecutiveAgent
from agents.cfo import CFOAgent
from agents.cmo import CMOAgent
from agents.coo import COOAgent
from agents.cto import CTOAgent
from agents.investor import InvestorAgent
from agents.schemas import AgentAnalysis, AgentResponse, BoardContext, BoardSummary
from engine import simulation as sim
from engine.scenarios import CUSTOM_CATEGORIES
from services import ai_service

log = logging.getLogger(__name__)

AGENTS: list[ExecutiveAgent] = [CFOAgent(), CTOAgent(), CMOAgent(), COOAgent(), InvestorAgent()]
AGENT_BY_KEY = {a.key: a for a in AGENTS}
_POOL = ThreadPoolExecutor(max_workers=5, thread_name_prefix="board")


class BoardResult(BaseModel):
    session_id: str
    context: BoardContext
    responses: list[AgentResponse]
    summary: BoardSummary


def projection(state: sim.CompanyState, action: sim.ActionParams, market: sim.MarketConditions) -> dict:
    """Deterministic engine preview so every agent argues about the same real numbers."""
    try:
        out = sim.apply_action(state, action, market)
    except sim.SimulationError as exc:
        return {"error": str(exc), "runway_before": state.runway}
    a = out.after
    baseline = sim.apply_action(state, sim.ActionParams(key="hold", label="Do nothing", category="hold"), market).after
    return {"baseline_cash_after": baseline.cash, "baseline_customers_after": baseline.customers,
            "baseline_runway_after": baseline.runway,
            "cash_after_decision": out.cash_after_decision, "cash_after": a.cash, "revenue_after": a.revenue,
            "expenses_after": a.expenses, "customers_after": a.customers, "new_customers": out.new_customers,
            "lost_customers": out.lost_customers, "runway_before": state.runway, "runway_after": a.runway,
            "morale_after": round(a.morale, 1), "quality_after": round(a.quality, 1), "health_after": a.health,
            "capacity_after": a.capacity, "warnings": out.warnings}


def build_context(company: dict, state: sim.CompanyState, scenario_title: str, situation: str, proposal: str,
                  reasoning: str, action: sim.ActionParams, market: sim.MarketConditions) -> BoardContext:
    return BoardContext(
        company_name=company["name"], industry=company["industry"], strategy=company["strategy"], month=state.month,
        cash=state.cash, revenue=state.revenue, expenses=state.expenses, net_burn=state.net_burn,
        runway_label=state.runway_label, customers=state.customers, employees=state.employees, morale=state.morale,
        quality=state.quality, health=state.health, arpc=state.arpc, churn_rate=state.churn_rate,
        team_capacity=state.capacity, scenario_title=scenario_title, scenario_situation=situation,
        proposal=proposal, ceo_reasoning=(reasoning or "").strip()[:1500], action=action.model_dump(),
        projection=projection(state, action, market))


def run_board(ctx: BoardContext, agents: Optional[list[ExecutiveAgent]] = None) -> BoardResult:
    """Run all agents concurrently. A failed or slow agent degrades to its own fallback; the board never fails."""
    agents = agents or AGENTS
    timeout = config.agent_timeout() + 5
    futures = {a.key: _POOL.submit(a.analyze, ctx) for a in agents}
    wait(list(futures.values()), timeout=timeout)
    responses: list[AgentResponse] = []
    for agent in agents:
        fut = futures[agent.key]
        try:
            responses.append(fut.result(timeout=0))
        except FutureTimeout:
            log.warning("%s timed out", agent.key)
            responses.append(agent._wrap(agent.safe_demo(ctx), "FALLBACK", "Timed out"))
        except Exception as exc:  # noqa: BLE001
            log.exception("%s crashed", agent.key)
            responses.append(agent._wrap(agent.safe_demo(ctx), "FALLBACK", type(exc).__name__))
    return BoardResult(session_id=uuid.uuid4().hex, context=ctx, responses=responses, summary=synthesize(responses))


def synthesize(responses: list[AgentResponse]) -> BoardSummary:
    """Deterministic synthesis. Reports disagreement honestly instead of forcing consensus."""
    by = {r.agent_key: r for r in responses}
    sup = [r for r in responses if r.position == "SUPPORT"]
    opp = [r for r in responses if r.position == "OPPOSE"]
    cau = [r for r in responses if r.position == "CAUTION"]

    disagreements: list[str] = []
    for s in sup:
        for o in opp:
            disagreements.append(f"{s.role.split(',')[0]} supports while {o.role.split(',')[0]} opposes.")
    if not disagreements and sup and cau:
        disagreements.append(f"{len(sup)} executive(s) support, {len(cau)} urge caution.")
    if not disagreements:
        disagreements.append("No direct split. The board leans the same way, so test it against the risks below.")

    fin = by.get("cfo")
    fin_obj = (fin.reasoning if fin and fin.position != "SUPPORT"
               else (opp[0].reasoning if opp else "No executive raised a financial objection."))
    growth_src = by.get("cmo")
    growth_arg = (growth_src.reasoning if growth_src and growth_src.position == "SUPPORT"
                  else (sup[0].reasoning if sup else "No executive made a strong growth case for this move."))
    critical = sorted([r for r in responses if r.position != "SUPPORT"] or responses,
                      key=lambda r: (r.position != "OPPOSE", -r.confidence_score))
    risk = f"{critical[0].role.split(',')[0]}: {critical[0].main_risk}"
    inv = by.get("investor")
    question = (inv.key_question if inv and inv.key_question else
                next((r.key_question for r in responses if r.key_question), "What evidence supports this decision?"))

    if len(sup) >= 4:
        consensus = "BOARD BACKS THE PROPOSAL"
    elif len(opp) >= 3:
        consensus = "BOARD MAJORITY OPPOSES"
    elif sup and opp:
        consensus = "BOARD IS SPLIT"
    else:
        consensus = "BOARD URGES CAUTION"
    sources = {r.source for r in responses}
    mode = "LIVE AI" if sources == {"LIVE"} else ("DEMO SIMULATION" if sources == {"DEMO"} else "MIXED (some fallbacks)")
    return BoardSummary(support=len(sup), oppose=len(opp), caution=len(cau), disagreements=disagreements[:4],
                        strongest_financial_objection=fin_obj, strongest_growth_argument=growth_arg,
                        most_important_risk=risk, key_question=question, consensus=consensus, mode=mode)


# ------------------------------------------------------------------ custom actions
_KEYWORDS = {
    "marketing": ["marketing", "campaign", "ads", "advertis", "brand", "influencer", "seo", "acquisition", "social"],
    "pricing": ["price", "pricing", "discount", "cheaper", "freemium", "tier"],
    "product": ["product", "feature", "engineer", "build", "quality", "ux", "platform", "roadmap"],
    "cost": ["cut", "reduce", "save", "lean", "cost", "budget", "layoff"],
    "hiring": ["hire", "hiring", "recruit", "team", "staff", "headcount"],
    "partnership": ["partner", "partnership", "channel", "reseller", "integration", "alliance"],
}


class CustomClassification(BaseModel):
    category: str
    rationale: str
    source: str


def classify_custom(description: str) -> CustomClassification:
    """LLM suggests a category (validated against the approved list); keyword rules otherwise.

    The classification is advice only. The CEO confirms the category and Python maps it to parameters.
    """
    text = (description or "").lower()
    if ai_service.live_enabled() and text.strip():
        try:
            raw = ai_service.chat_json(
                "Classify a startup CEO's proposed action into exactly one category. Reply with JSON "
                '{"category": one of ' + str(list(CUSTOM_CATEGORIES)) + ', "rationale": one sentence}.',
                description[:800], temperature=0, max_tokens=120)
            cat = str(raw.get("category", "")).strip().lower()
            if cat in CUSTOM_CATEGORIES:
                return CustomClassification(category=cat, rationale=str(raw.get("rationale", ""))[:300], source="LIVE")
        except (ai_service.AIUnavailable, ValidationError, AttributeError) as exc:
            log.info("custom classification fell back: %s", exc)
    scores = {k: sum(len(re.findall(w, text)) for w in ws) for k, ws in _KEYWORDS.items()}
    best = max(scores, key=lambda k: scores[k])
    if scores[best] == 0:
        best = "marketing"
        why = "No clear signal in the description; defaulting to marketing. Adjust the category if needed."
    else:
        why = f"Keyword match suggests this is primarily a {CUSTOM_CATEGORIES[best].lower()} action."
    return CustomClassification(category=best, rationale=why, source="DEMO")


# ---------------------------------------------------------------- post-decision
def post_decision_review(outcome: sim.Outcome) -> list[dict]:
    """Brief, deterministic reaction from each executive to the computed outcome (engine numbers only)."""
    b, a = outcome.before, outcome.after
    cash_d, cust_d = a.cash - b.cash, a.customers - b.customers
    morale_d, q_d = a.morale - b.morale, a.quality - b.quality
    rw = a.runway_label
    lines = {
        "cfo": (f"Cash moved {cash_d:+,.0f} to ${a.cash:,.0f}. Runway is now {rw}."
                + (" That is below my comfort level." if (a.runway or 99) < 6 else " Acceptable for now.")),
        "cto": f"Product quality {b.quality:.0f} -> {a.quality:.0f} ({q_d:+.0f})."
               + (" Pending improvements land next month." if a.pending else ""),
        "cmo": f"Customer base {b.customers} -> {a.customers} ({cust_d:+d}). "
               + ("Momentum is back." if cust_d > 0 else "We are losing ground in the market."),
        "coo": f"Morale {b.morale:.0f} -> {a.morale:.0f} ({morale_d:+.0f}); team load {a.load:.0%} of capacity.",
        "investor": f"Health {b.health:.0f} -> {a.health:.0f}. Status: {a.status}. "
                    + ("I'll want to see this trend hold." if a.health >= b.health else "This needs to turn around fast."),
    }
    return [{"agent_key": k, "name": AGENT_BY_KEY[k].name, "role": AGENT_BY_KEY[k].title, "line": v}
            for k, v in lines.items()]


def to_storage(result: BoardResult) -> dict:
    s = result.summary
    return {"session": result.session_id, "support": s.support, "oppose": s.oppose, "caution": s.caution,
            "consensus": s.consensus, "mode": s.mode,
            "positions": {r.agent_key: r.position for r in result.responses}}


def responses_for_db(result: BoardResult) -> list[dict]:
    return [r.model_dump() for r in result.responses]


def fallback_analysis_for_test(agent: ExecutiveAgent, ctx: BoardContext) -> AgentAnalysis:
    return agent.safe_demo(ctx)
