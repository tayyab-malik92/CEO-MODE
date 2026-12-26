"""Application service layer: glue between UI, engine, agents and persistence.

UI code calls these functions; it never computes financial outcomes itself.
"""
from __future__ import annotations

import logging
from typing import Optional

from agents import orchestrator
from agents.investor import InvestorAgent, pitch_score_and_verdict
from database import repository as repo
from engine import scenarios as sc
from engine import simulation as sim

log = logging.getLogger(__name__)
_investor = InvestorAgent()


def company_bundle(user_id: int) -> Optional[dict]:
    row = repo.get_company_for_user(user_id)
    if row is None:
        return None
    company = dict(row)
    return {"company": company, "state": repo.latest_state(company["id"])}


def current_scenario(state: sim.CompanyState) -> sc.Scenario:
    return sc.scenario_for(state.scenario_index)


def convene_board(company: dict, state: sim.CompanyState, title: str, situation: str, proposal: str,
                  reasoning: str, action: sim.ActionParams, market: sim.MarketConditions) -> orchestrator.BoardResult:
    ctx = orchestrator.build_context(company, state, title, situation, proposal, reasoning, action, market)
    result = orchestrator.run_board(ctx)
    repo.save_agent_responses(company["id"], result.session_id, proposal, orchestrator.responses_for_db(result))
    return result


def execute_decision(company_id: int, kind: str, scenario_key: str, action: sim.ActionParams,
                     market: sim.MarketConditions, reasoning: str, idempotency_key: str,
                     board: Optional[orchestrator.BoardResult] = None, severity: Optional[str] = None) -> dict:
    """Re-reads the authoritative DB state, applies the action in Python, and persists atomically."""
    state = repo.latest_state(company_id)
    outcome = sim.apply_action(state, action, market)
    did = repo.record_decision(
        company_id, kind, scenario_key, action, reasoning, outcome,
        board=orchestrator.to_storage(board) if board else None,
        ai_mode=board.summary.mode if board else None, idempotency_key=idempotency_key,
        board_session=board.session_id if board else None, crisis_severity=severity,
        advance_scenario=(kind == "scenario"))
    unlocked = repo.sync_achievements(company_id)
    return {"decision_id": did, "outcome": outcome, "review": orchestrator.post_decision_review(outcome),
            "unlocked": unlocked}


def evaluate_pitch(company_id: int, pitch: dict, state: sim.CompanyState) -> dict:
    metrics = {"cash": state.cash, "revenue": state.revenue, "expenses": state.expenses,
               "customers": state.customers, "runway": state.runway, "month": state.month}
    ev, source, err = _investor.evaluate_pitch(pitch, metrics)
    score, verdict = pitch_score_and_verdict(ev)
    result = {**ev.model_dump(), "score": score, "verdict": verdict, "dimensions": ev.dimension_scores(),
              "error": err}
    repo.save_investor_evaluation(company_id, pitch, result, source)
    unlocked = repo.sync_achievements(company_id)
    return {"result": result, "source": source, "unlocked": unlocked}
