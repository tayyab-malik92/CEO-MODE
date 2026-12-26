"""CEO Command Center."""
from __future__ import annotations

import streamlit as st

from components import charts
from components.metric_cards import company_metrics, progress_bar
from components.sidebar import go
from components.styles import C, POSITION_COLORS, disclaimer, esc, html_block, icon, page_header, pill, section
from database import repository as repo
from engine import progression
from engine.simulation import CompanyState
from services import game_service as gs
from views.decision_flow import flash

OBJECTIVES = {
    "Aggressive Growth": "Double the customer base while keeping 3+ months of runway",
    "Sustainable Growth": "Reach cash-flow positive without dropping below 6 months of runway",
    "Product First": "Push product quality above 90 and churn below 3%",
    "Capital Preservation": "Keep 8+ months of runway while growing revenue",
}
STATUS_COLOR = {"STABLE": C["secondary"], "PROFITABLE": C["secondary"], "AT RISK": C["highlight"],
                "CRITICAL": C["danger"], "INSOLVENT": C["danger"]}


def render(bundle: dict) -> None:
    company, s = bundle["company"], bundle["state"]
    cid = company["id"]
    history = repo.state_history(cid)
    prev = CompanyState(**{k: history[-2][k] for k in CompanyState.model_fields if k in history[-2]}) \
        if len(history) > 1 else None
    xp = repo.total_xp(cid)
    lvl = progression.level_for(xp)
    flash()

    right = (pill(s.status, STATUS_COLOR.get(s.status, C["muted"])) + " " + pill(f"MONTH {s.month}", C["primary"]) + " "
             + pill(f"LV {lvl['index']} · {lvl['name'].upper()}", C["highlight"]))
    page_header(f"Command Center · {company['industry']}", company["name"],
                f"CEO {company['ceo_name']} · Strategy: {company['strategy']} · Objective: {OBJECTIVES[company['strategy']]}",
                right)
    if st.session_state.get("is_demo"):
        html_block(f'<div style="margin:.3rem 0 .8rem">{pill("DEMO COMPANY · resettable in Settings", C["muted"])}</div>')
    if s.status == "INSOLVENT":
        st.error("The company ran out of cash and is insolvent in this simulation. Review the CEO Report, then "
                 "reset the company in Settings.")

    company_metrics(s, prev)

    # Next decision + board alerts
    scen = gs.current_scenario(s)
    c1, c2 = st.columns([1.15, 1])
    with c1:
        section("Your next CEO decision", "target")
        html_block(f"""<div class="cm-banner" style="height:100%"><div style="display:flex;gap:.4rem">
          {pill(scen.kicker, C['highlight'])}{pill('SEVERITY ' + scen.severity, C['danger'] if scen.severity == 'HIGH' else C['highlight'])}</div>
          <div style="font-size:1.35rem;font-weight:800;margin:.55rem 0 .35rem">{esc(scen.title)}</div>
          <p style="color:{C['text']};font-size:.95rem;margin:0">{esc(scen.situation)}</p></div>""")
        st.write("")
        b1, b2 = st.columns(2)
        with b1:
            st.button("Open Decision Center", type="primary", on_click=go, args=("decisions",), width="stretch",
                      disabled=s.status == "INSOLVENT")
        with b2:
            st.button("Consult the Executive Board", on_click=go, args=("boardroom",), width="stretch",
                      disabled=s.status == "INSOLVENT")
    with c2:
        section("Executive board alerts", "users")
        resp = repo.latest_agent_responses(cid)
        if resp:
            items = "".join(
                f"""<li><span style="min-width:78px">{pill(r['position'], POSITION_COLORS[r['position']])}</span>
                <span><b>{esc(r['role'].split(',')[0])}</b>: {esc(r['main_risk'])}</span></li>""" for r in resp)
            html_block(f'<div class="cm-card"><div class="cm-muted" style="font-size:.76rem;margin-bottom:.3rem">'
                       f'On: "{esc(resp[0]["proposal"])}" · {esc(resp[0]["source"])}</div><ul class="cm-list">{items}</ul></div>')
        else:
            html_block(f'<div class="cm-empty">{icon("users", 26, C["muted"])}<div style="margin-top:.5rem">'
                       f'The board hasn\'t met yet. Bring them a proposal.</div></div>')

    section("Company trajectory", "activity")
    df = charts.history_frame(history)
    if len(df) < 2:
        html_block('<div class="cm-empty" style="margin-bottom:.8rem">Charts fill in from real simulation records. '
                   'Make your first decision to see the trend.</div>')
    g1, g2 = st.columns(2)
    with g1:
        charts.cash_chart(df)
        charts.customers_chart(df)
    with g2:
        charts.revenue_expense_chart(df)
        charts.health_chart(df)

    decs = repo.decisions(cid)
    pitches = len(repo.investor_evaluations(cid))
    c3, c4, c5 = st.columns([1.1, 1, .9])
    with c3:
        section("Company activity", "file-text")
        acts = repo.activity(cid, 8)
        kind_icon = {"scenario": "target", "crisis": "alert-triangle", "pitch": "presentation", "achievement": "award",
                     "founded": "flag"}
        items = "".join(
            f"""<li>{icon(kind_icon.get(a['kind'], 'activity'), 16, C['primary'])}<div><div style="font-weight:600">{esc(a['title'])}</div>
            <div class="cm-muted" style="font-size:.78rem">{esc(a['detail'])}</div></div></li>""" for a in acts)
        html_block(f'<div class="cm-card"><ul class="cm-list">{items}</ul></div>')
    with c4:
        section("Current objectives", "flag")
        prog = progression.mission_progress(s, decs, pitches)
        have = {a["key"] for a in repo.achievements(cid)}
        rows = ""
        for m in progression.MISSIONS:
            done = m.key in have
            col = C["secondary"] if done else C["primary"]
            rows += (f'<div style="padding:.45rem 0;border-bottom:1px solid {C["border"]}"><div style="display:flex;'
                     f'justify-content:space-between;font-size:.84rem"><span>{icon("check" if done else m.icon, 14, col)} '
                     f'{esc(m.title)}</span><span class="cm-mono cm-muted">+{m.xp}</span></div>'
                     f'{progress_bar(1.0 if done else prog.get(m.key, 0), col)}</div>')
        html_block(f'<div class="cm-card">{rows}</div>')
    with c5:
        section("CEO progress", "award")
        nxt = f"{lvl['next_threshold'] - xp} XP to {lvl['next_name']}" if lvl["next_threshold"] else "Maximum level"
        ach = repo.achievements(cid)
        badges = "".join(pill(progression.MISSION_BY_KEY[a["key"]].title, C["secondary"]) + " " for a in ach) or \
            '<span class="cm-muted" style="font-size:.8rem">No achievements yet.</span>'
        html_block(f"""<div class="cm-card"><div style="display:flex;align-items:center;gap:.7rem">
          <div style="width:46px;height:46px;border-radius:12px;background:{C['highlight']}22;display:flex;align-items:center;
          justify-content:center;border:1px solid {C['highlight']}55">{icon('crown', 22, C['highlight'])}</div>
          <div><div style="font-weight:800">Level {lvl['index']} · {esc(lvl['name'])}</div>
          <div class="cm-muted" style="font-size:.78rem">{xp} XP · {esc(nxt)}</div></div></div>
          {progress_bar(lvl['progress'], C['highlight'])}
          <div class="cm-eyebrow" style="margin-top:.9rem">Achievements ({len(ach)}/{len(progression.MISSIONS)})</div>
          <div style="display:flex;flex-wrap:wrap;gap:.3rem;margin-top:.4rem">{badges}</div>
          <div class="cm-muted" style="font-size:.76rem;margin-top:.8rem">Decisions made: {len(decs)}</div></div>""")
        st.write("")
        st.button("Open CEO Report", on_click=go, args=("report",), width="stretch")
    disclaimer()
