"""Data access. Every query is scoped by user_id or company_id for isolation."""
from __future__ import annotations

import json
import logging
import sqlite3
from typing import Optional

from database.connection import read, transaction
from engine import progression
from engine.simulation import ActionParams, CompanyState, Outcome, PendingEffect

log = logging.getLogger(__name__)


class DuplicateDecision(Exception):
    pass


# ----------------------------------------------------------------------- users
def create_user(username: str, display_name: str, password_hash: str, is_demo: bool = False) -> int:
    with transaction() as c:
        cur = c.execute(
            "INSERT INTO users (username, display_name, password_hash, is_demo) VALUES (?, ?, ?, ?)",
            (username, display_name, password_hash, int(is_demo)))
        return int(cur.lastrowid)


def get_user_by_username(username: str) -> Optional[sqlite3.Row]:
    with read() as c:
        return c.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def get_user(user_id: int) -> Optional[sqlite3.Row]:
    with read() as c:
        return c.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


# ------------------------------------------------------------------- companies
def _state_row_values(company_id: int, s: CompanyState, decision_id: Optional[int]) -> tuple:
    return (company_id, decision_id, s.month, s.cash, s.revenue, s.expenses, s.customers, s.employees, s.morale,
            s.quality, s.arpc, s.churn_rate, s.health, s.risk, s.growth, s.status, s.scenario_index,
            json.dumps([p.model_dump() for p in s.pending]))


_INSERT_STATE = """INSERT INTO simulation_states (company_id, decision_id, month, cash, revenue, expenses, customers,
    employees, morale, quality, arpc, churn_rate, health, risk, growth, status, scenario_index, pending_json)
    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"""


def create_company(user_id: int, name: str, ceo_name: str, industry: str, description: str, strategy: str,
                   state: CompanyState) -> int:
    """Idempotent: one company per user (UNIQUE user_id). Returns existing id if already created."""
    with transaction() as c:
        existing = c.execute("SELECT id FROM companies WHERE user_id = ?", (user_id,)).fetchone()
        if existing:
            return int(existing["id"])
        cur = c.execute(
            "INSERT INTO companies (user_id, name, ceo_name, industry, description, strategy) VALUES (?,?,?,?,?,?)",
            (user_id, name, ceo_name, industry, description, strategy))
        cid = int(cur.lastrowid)
        c.execute(_INSERT_STATE, _state_row_values(cid, state, None))
        c.execute("INSERT INTO activity (company_id, kind, title, detail) VALUES (?,?,?,?)",
                  (cid, "founded", f"{name} founded", f"{ceo_name} took the CEO seat with $50,000 in capital."))
        return cid


def get_company_for_user(user_id: int) -> Optional[sqlite3.Row]:
    with read() as c:
        return c.execute("SELECT * FROM companies WHERE user_id = ?", (user_id,)).fetchone()


def delete_company_for_user(user_id: int) -> None:
    with transaction() as c:
        c.execute("DELETE FROM companies WHERE user_id = ?", (user_id,))


def _row_to_state(r: sqlite3.Row) -> CompanyState:
    return CompanyState(
        month=r["month"], cash=r["cash"], revenue=r["revenue"], expenses=r["expenses"], customers=r["customers"],
        employees=r["employees"], morale=r["morale"], quality=r["quality"], arpc=r["arpc"],
        churn_rate=r["churn_rate"], health=r["health"], risk=r["risk"], growth=r["growth"], status=r["status"],
        scenario_index=r["scenario_index"],
        pending=[PendingEffect(**p) for p in json.loads(r["pending_json"] or "[]")])


def latest_state(company_id: int) -> CompanyState:
    with read() as c:
        r = c.execute("SELECT * FROM simulation_states WHERE company_id = ? ORDER BY id DESC LIMIT 1",
                      (company_id,)).fetchone()
    if r is None:
        raise LookupError(f"No simulation state for company {company_id}")
    return _row_to_state(r)


def first_state(company_id: int) -> CompanyState:
    with read() as c:
        r = c.execute("SELECT * FROM simulation_states WHERE company_id = ? ORDER BY id ASC LIMIT 1",
                      (company_id,)).fetchone()
    return _row_to_state(r)


def state_history(company_id: int) -> list[dict]:
    with read() as c:
        rows = c.execute("SELECT * FROM simulation_states WHERE company_id = ? ORDER BY id ASC",
                         (company_id,)).fetchall()
    return [dict(r) for r in rows]


# ------------------------------------------------------------------- decisions
def record_decision(company_id: int, kind: str, scenario_key: str, action: ActionParams, ceo_reasoning: str,
                    outcome: Outcome, board: Optional[dict], ai_mode: Optional[str], idempotency_key: str,
                    board_session: Optional[str] = None, crisis_severity: Optional[str] = None,
                    advance_scenario: bool = True) -> int:
    """Atomically persist decision + new state + activity + crisis log + link agent responses.

    The idempotency key (UNIQUE) prevents a Streamlit rerun or double-click from applying a decision twice.
    The `before` state is verified against the latest stored state so stale UI cannot overwrite newer data.
    """
    with transaction() as c:
        if c.execute("SELECT 1 FROM decisions WHERE idempotency_key = ?", (idempotency_key,)).fetchone():
            raise DuplicateDecision("This decision has already been applied.")
        latest = c.execute("SELECT month, cash FROM simulation_states WHERE company_id = ? ORDER BY id DESC LIMIT 1",
                           (company_id,)).fetchone()
        if latest is None or latest["month"] != outcome.before.month or abs(latest["cash"] - outcome.before.cash) > 0.01:
            raise DuplicateDecision("Company state changed since this decision was prepared. Please review again.")
        after = outcome.after.model_copy()
        if advance_scenario:
            after.scenario_index = outcome.before.scenario_index + 1
        cur = c.execute(
            """INSERT INTO decisions (company_id, month, kind, scenario_key, action_key, title, ceo_reasoning,
               params_json, before_json, after_json, explanation_json, board_json, ai_mode, idempotency_key)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (company_id, outcome.before.month, kind, scenario_key, action.key, action.label, ceo_reasoning,
             action.model_dump_json(), outcome.before.model_dump_json(), after.model_dump_json(),
             json.dumps({"lines": outcome.explanation, "warnings": outcome.warnings,
                         "cash_after_decision": outcome.cash_after_decision}),
             json.dumps(board) if board else None, ai_mode, idempotency_key))
        did = int(cur.lastrowid)
        c.execute(_INSERT_STATE, _state_row_values(company_id, after, did))
        if board_session:
            c.execute("UPDATE agent_responses SET decision_id = ? WHERE board_session = ? AND company_id = ?",
                      (did, board_session, company_id))
        if kind == "crisis":
            c.execute("INSERT INTO crisis_events (company_id, decision_id, crisis_key, severity, response_key) "
                      "VALUES (?,?,?,?,?)", (company_id, did, scenario_key, crisis_severity or "HIGH", action.key))
        delta = after.cash - outcome.before.cash
        c.execute("INSERT INTO activity (company_id, kind, title, detail) VALUES (?,?,?,?)",
                  (company_id, kind, action.label,
                   f"Month {outcome.before.month} -> {after.month}. Cash {delta:+,.0f}, customers "
                   f"{after.customers - outcome.before.customers:+d}, health {after.health - outcome.before.health:+.0f}."))
        return did


def _decision_dict(r: sqlite3.Row) -> dict:
    return {"id": r["id"], "month": r["month"], "kind": r["kind"], "scenario_key": r["scenario_key"],
            "action_key": r["action_key"], "title": r["title"], "ceo_reasoning": r["ceo_reasoning"],
            "params": json.loads(r["params_json"]), "before": json.loads(r["before_json"]),
            "after": json.loads(r["after_json"]), "explanation": json.loads(r["explanation_json"]),
            "board": json.loads(r["board_json"]) if r["board_json"] else None, "ai_mode": r["ai_mode"],
            "created_at": r["created_at"]}


def decisions(company_id: int) -> list[dict]:
    with read() as c:
        rows = c.execute("SELECT * FROM decisions WHERE company_id = ? ORDER BY id ASC", (company_id,)).fetchall()
    return [_decision_dict(r) for r in rows]


def last_decision(company_id: int) -> Optional[dict]:
    with read() as c:
        r = c.execute("SELECT * FROM decisions WHERE company_id = ? ORDER BY id DESC LIMIT 1",
                      (company_id,)).fetchone()
    return _decision_dict(r) if r else None


def crisis_history(company_id: int) -> list[dict]:
    with read() as c:
        rows = c.execute("""SELECT ce.*, d.title, d.before_json, d.after_json FROM crisis_events ce
                            JOIN decisions d ON d.id = ce.decision_id WHERE ce.company_id = ?
                            ORDER BY ce.id DESC""", (company_id,)).fetchall()
    return [dict(r) for r in rows]


# -------------------------------------------------------------- agent responses
def save_agent_responses(company_id: int, board_session: str, proposal: str, responses: list[dict]) -> None:
    with transaction() as c:
        for r in responses:
            c.execute("""INSERT OR IGNORE INTO agent_responses (company_id, board_session, agent_key, agent_name, role,
                         position, reasoning, main_risk, recommendation, confidence, key_question, source, proposal)
                         VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                      (company_id, board_session, r["agent_key"], r["agent_name"], r["role"], r["position"],
                       r["reasoning"], r["main_risk"], r["recommendation"], r["confidence_score"],
                       r.get("key_question"), r["source"], proposal[:500]))


def latest_agent_responses(company_id: int) -> list[dict]:
    with read() as c:
        sess = c.execute("SELECT board_session FROM agent_responses WHERE company_id = ? ORDER BY id DESC LIMIT 1",
                         (company_id,)).fetchone()
        if not sess:
            return []
        rows = c.execute("SELECT * FROM agent_responses WHERE company_id = ? AND board_session = ? ORDER BY id",
                         (company_id, sess["board_session"])).fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------- investor evaluations
def save_investor_evaluation(company_id: int, pitch: dict, result: dict, source: str) -> int:
    with transaction() as c:
        cur = c.execute("""INSERT INTO investor_evaluations (company_id, pitch_json, result_json, score, verdict, source)
                           VALUES (?,?,?,?,?,?)""",
                        (company_id, json.dumps(pitch), json.dumps(result), int(result["score"]), result["verdict"],
                         source))
        c.execute("INSERT INTO activity (company_id, kind, title, detail) VALUES (?,?,?,?)",
                  (company_id, "pitch", f"Investor pitch: {result['verdict']}",
                   f"Simulated investor score {result['score']}/100."))
        return int(cur.lastrowid)


def investor_evaluations(company_id: int) -> list[dict]:
    with read() as c:
        rows = c.execute("SELECT * FROM investor_evaluations WHERE company_id = ? ORDER BY id DESC",
                         (company_id,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["pitch"] = json.loads(d.pop("pitch_json"))
        d["result"] = json.loads(d.pop("result_json"))
        out.append(d)
    return out


# ------------------------------------------------------------ achievements / XP
def sync_achievements(company_id: int) -> list[str]:
    """Unlock any newly completed missions. Returns keys unlocked by this call (idempotent)."""
    state = latest_state(company_id)
    decs = decisions(company_id)
    pitches = len(investor_evaluations(company_id))
    done = progression.evaluate_missions(state, decs, pitches)
    new: list[str] = []
    with transaction() as c:
        have = {r["key"] for r in c.execute("SELECT key FROM achievements WHERE company_id = ?", (company_id,))}
        for key in done - have:
            m = progression.MISSION_BY_KEY[key]
            c.execute("INSERT OR IGNORE INTO achievements (company_id, key, xp) VALUES (?,?,?)", (company_id, key, m.xp))
            c.execute("INSERT INTO activity (company_id, kind, title, detail) VALUES (?,?,?,?)",
                      (company_id, "achievement", f"Achievement unlocked: {m.title}", f"+{m.xp} XP"))
            new.append(key)
    return new


def achievements(company_id: int) -> list[dict]:
    with read() as c:
        return [dict(r) for r in c.execute("SELECT * FROM achievements WHERE company_id = ? ORDER BY id",
                                           (company_id,)).fetchall()]


def total_xp(company_id: int) -> int:
    with read() as c:
        r = c.execute("SELECT COALESCE(SUM(xp), 0) AS xp FROM achievements WHERE company_id = ?",
                      (company_id,)).fetchone()
    return int(r["xp"])


def activity(company_id: int, limit: int = 8) -> list[dict]:
    with read() as c:
        return [dict(r) for r in c.execute("SELECT * FROM activity WHERE company_id = ? ORDER BY id DESC LIMIT ?",
                                           (company_id, limit)).fetchall()]
