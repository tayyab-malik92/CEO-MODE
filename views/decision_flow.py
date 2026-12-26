"""Shared proposal -> board -> CEO approval -> engine -> outcome flow.

Session state only holds the in-flight proposal; the DB is re-read and is authoritative when executing.
"""
from __future__ import annotations

import uuid
from typing import Optional

import streamlit as st

from components.agent_cards import board_grid, summary_panel
from components.metric_cards import before_after
from components.sidebar import go
from components.styles import C, esc, html_block, icon, pill, section
from database.repository import DuplicateDecision
from engine import progression
from engine.simulation import ActionParams, MarketConditions, SimulationError
from services import game_service as gs

FLOW_KEY = "flow"
RESULT_KEY = "last_result"


def start_proposal(bundle: dict, *, kind: str, scenario_key: str, title: str, situation: str,
                   action: ActionParams, market: MarketConditions, reasoning: str,
                   severity: Optional[str] = None, origin: str) -> None:
    """Run the board once for this proposal and store it for review (no duplicate LLM calls on rerun)."""
    with st.status("Convening the executive board...", expanded=True) as status:
        st.write("Preparing structured company context and engine projection")
        st.write("Five executives analysing independently and concurrently")
        result = gs.convene_board(bundle["company"], bundle["state"], title, situation, action.label, reasoning,
                                  action, market)
        st.write(f"Validated {len(result.responses)} responses · {result.summary.mode}")
        status.update(label="The board has spoken", state="complete", expanded=False)
    st.session_state[FLOW_KEY] = {
        "kind": kind, "scenario_key": scenario_key, "title": title, "action": action, "market": market,
        "reasoning": reasoning, "severity": severity, "board": result, "idem": uuid.uuid4().hex, "origin": origin,
        "month": bundle["state"].month,
    }
    st.session_state.pop(RESULT_KEY, None)


def _execute(company_id: int) -> None:
    flow = st.session_state.get(FLOW_KEY)
    if not flow:
        return
    try:
        res = gs.execute_decision(company_id, flow["kind"], flow["scenario_key"], flow["action"], flow["market"],
                                  flow["reasoning"], flow["idem"], board=flow["board"], severity=flow["severity"])
        st.session_state[RESULT_KEY] = {**res, "title": flow["action"].label, "origin": flow["origin"],
                                        "board": flow["board"].summary}
        st.session_state.pop(FLOW_KEY, None)
    except DuplicateDecision as exc:
        st.session_state.pop(FLOW_KEY, None)
        st.session_state["flash_warn"] = str(exc)
    except SimulationError as exc:
        st.session_state["flash_warn"] = str(exc)


def _cancel() -> None:
    st.session_state.pop(FLOW_KEY, None)


def render_pending(bundle: dict, origin: str) -> bool:
    """Render the board debate and CEO approval if a proposal from this origin is pending. Returns True if shown."""
    flow = st.session_state.get(FLOW_KEY)
    if not flow or flow["origin"] != origin:
        return False
    if flow["month"] != bundle["state"].month:
        st.session_state.pop(FLOW_KEY, None)
        return False
    board = flow["board"]
    a: ActionParams = flow["action"]
    html_block(f"""<div class="cm-card elev" style="margin-bottom:1rem"><div class="cm-eyebrow">CEO proposal</div>
      <div style="font-size:1.15rem;font-weight:700;margin:.2rem 0">{esc(a.label)}</div>
      <div class="cm-muted" style="font-size:.88rem">Reasoning: "{esc(flow['reasoning'] or 'No reasoning given.')}"</div>
      <div style="margin-top:.6rem;display:flex;gap:.4rem;flex-wrap:wrap">
      {pill(f"Immediate cost ${a.immediate_cost:,.0f}", C['highlight'])}
      {pill(f"Recurring {a.recurring_expense_delta + a.hires * 1600:+,.0f}/mo", C['muted'])}
      {''.join(pill(n, C['muted']) for n in a.notes[:2])}</div></div>""")
    board_grid(board.responses)
    st.write("")
    summary_panel(board.summary)

    proj = board.context.projection
    section("CEO final authority", "crown")
    if "error" in proj:
        st.error(proj["error"])
    else:
        html_block(f"""<div class="cm-card"><div style="display:flex;gap:1.6rem;flex-wrap:wrap;font-size:.9rem">
          <div><div class="cm-eyebrow">Engine projection: cash at month end</div><div class="cm-mono" style="font-size:1.2rem">${proj['cash_after']:,.0f}</div>
          <div class="cm-muted" style="font-size:.75rem">vs ${proj['baseline_cash_after']:,.0f} if you do nothing</div></div>
          <div><div class="cm-eyebrow">Customers</div><div class="cm-mono" style="font-size:1.2rem">{proj['customers_after']}</div>
          <div class="cm-muted" style="font-size:.75rem">vs {proj['baseline_customers_after']} if you do nothing</div></div>
          <div><div class="cm-eyebrow">Monthly expenses</div><div class="cm-mono" style="font-size:1.2rem">${proj['expenses_after']:,.0f}</div></div>
          <div><div class="cm-eyebrow">Morale</div><div class="cm-mono" style="font-size:1.2rem">{proj['morale_after']:.0f}</div></div>
          </div><p class="cm-muted" style="font-size:.78rem;margin:.6rem 0 0">The board advises. You decide. Projections come from
          the same deterministic engine that will apply the decision.</p></div>""")
    st.write("")
    c1, c2, _ = st.columns([1.2, 1, 2])
    with c1:
        st.button("Approve and execute decision", type="primary", key=f"approve_{origin}",
                  on_click=_execute, args=(bundle["company"]["id"],), width="stretch", disabled="error" in proj)
    with c2:
        st.button("Reject and rethink", key=f"cancel_{origin}", on_click=_cancel, width="stretch")
    return True


def render_result(origin: str) -> bool:
    res = st.session_state.get(RESULT_KEY)
    if not res or res["origin"] != origin:
        return False
    o = res["outcome"]
    html_block(f"""<div class="cm-banner"><div class="cm-eyebrow">Decision executed · Month {o.before.month} → {o.after.month}</div>
      <div style="font-size:1.4rem;font-weight:800;margin:.25rem 0">{esc(res['title'])}</div>
      <div class="cm-muted">Board position at the time: {res['board'].support} support · {res['board'].caution} caution ·
      {res['board'].oppose} oppose ({esc(res['board'].mode)})</div></div>""")
    for w in o.warnings:
        st.warning(w)
    for key in res.get("unlocked", []):
        m = progression.MISSION_BY_KEY[key]
        st.success(f"Achievement unlocked: {m.title} (+{m.xp} XP)")
    section("Before and after", "activity")
    before_after(o.before, o.after)
    section("Why the numbers changed", "zap")
    items = "".join(f"<li>{icon('check', 15, C['secondary'])}<span>{esc(line)}</span></li>" for line in o.explanation)
    html_block(f'<div class="cm-card"><ul class="cm-list">{items}</ul></div>')
    section("Post-decision board review", "users")
    cols = st.columns(5)
    for col, r in zip(cols, res["review"]):
        with col:
            html_block(f'<div class="cm-card" style="font-size:.84rem"><div style="font-weight:700">{esc(r["name"])}</div>'
                       f'<div class="cm-muted" style="font-size:.72rem;margin-bottom:.4rem">{esc(r["role"])}</div>{esc(r["line"])}</div>')
    st.write("")
    c1, c2, c3, _ = st.columns([1, 1, 1, 1.5])
    with c1:
        st.button("Back to Command Center", type="primary", on_click=_go_clear, args=("dashboard",), key=f"r_dash_{origin}",
                  width="stretch")
    with c2:
        st.button("Next decision", on_click=_go_clear, args=("decisions",), key=f"r_next_{origin}", width="stretch")
    with c3:
        st.button("CEO Reality Check", on_click=_go_clear, args=("report",), key=f"r_rep_{origin}", width="stretch")
    return True


def _go_clear(page: str) -> None:
    st.session_state.pop(RESULT_KEY, None)
    go(page)


def flash() -> None:
    if msg := st.session_state.pop("flash_warn", None):
        st.warning(msg)
    if msg := st.session_state.pop("flash", None):
        st.success(msg)
