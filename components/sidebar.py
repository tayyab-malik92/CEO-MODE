"""Navigation state and the persistent sidebar shell."""
from __future__ import annotations

import streamlit as st

from components.metric_cards import progress_bar
from components.styles import C, esc, html_block, icon, pill
from database import repository as repo
from engine import progression
from services import ai_service

NAV = [
    ("dashboard", "Command Center", "layout"),
    ("company", "My Company", "building"),
    ("boardroom", "Executive Board", "users"),
    ("decisions", "Decision Center", "target"),
    ("crisis", "Crisis Room", "alert-triangle"),
    ("pitch", "Investor Pitch", "presentation"),
    ("report", "CEO Report", "file-text"),
    ("settings", "Settings", "settings"),
]
PROTECTED = {k for k, _, _ in NAV} | {"onboarding"}


def go(page: str) -> None:
    st.session_state["page"] = page


def logout() -> None:
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    st.session_state["page"] = "landing"


def logo(size: int = 30) -> str:
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">'
            '<rect width="32" height="32" rx="8" fill="url(#g)"/><path d="M9 21.5 14 15l3.5 3.5L23 10.5" stroke="white" '
            'stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/><circle cx="23" cy="10.5" r="2" fill="#F4B860"/>'
            '<defs><linearGradient id="g" x1="0" y1="0" x2="32" y2="32"><stop stop-color="#8B5CF6"/>'
            '<stop offset="1" stop-color="#22D3A6"/></linearGradient></defs></svg>')


def render_sidebar(company: dict, state) -> None:
    xp = repo.total_xp(company["id"])
    lvl = progression.level_for(xp)
    ai = ai_service.status()
    with st.sidebar:
        html_block(f"""<div style="display:flex;align-items:center;gap:.6rem;margin-bottom:1.1rem">{logo()}
          <div><div style="font-weight:800;letter-spacing:.06em">CEO MODE</div>
          <div style="font-size:.62rem;color:{C['muted']};letter-spacing:.14em">BUSINESS SIMULATOR</div></div></div>
          <div class="cm-card" style="padding:.85rem .9rem;margin-bottom:.9rem">
            <div class="cm-eyebrow" style="font-size:.62rem">Company</div>
            <div style="font-weight:800;font-size:1.05rem">{esc(company['name'])}</div>
            <div style="font-size:.78rem;color:{C['muted']}">{esc(company['industry'])} · Month {state.month}</div>
            <div style="margin-top:.6rem;display:flex;align-items:center;gap:.5rem">
              <div style="width:28px;height:28px;border-radius:50%;background:{C['elev']};display:flex;align-items:center;
                justify-content:center;border:1px solid {C['border']}">{icon('crown', 14, C['highlight'])}</div>
              <div><div style="font-size:.82rem;font-weight:600">{esc(company['ceo_name'])}</div>
              <div style="font-size:.7rem;color:{C['highlight']}">Lv {lvl['index']} · {esc(lvl['name'])}</div></div></div>
            {progress_bar(lvl['progress'], C['highlight'])}
            <div style="font-size:.66rem;color:{C['muted']};margin-top:.25rem">{xp} XP
            {f"· {lvl['next_threshold'] - xp} to {esc(lvl['next_name'])}" if lvl['next_threshold'] else '· Max level'}</div>
          </div>""")
        current = st.session_state.get("page")
        for key, label, _ in NAV:
            st.button(label, key=f"nav_{key}", on_click=go, args=(key,),
                      type="primary" if current == key else "secondary", width="stretch")

        alerts = []
        if state.status in ("CRITICAL", "INSOLVENT"):
            alerts.append((C["danger"], f"Runway {state.runway_label}. Status {state.status}."))
        elif state.status == "AT RISK":
            alerts.append((C["highlight"], f"Runway is {state.runway_label}."))
        if state.load > 1:
            alerts.append((C["highlight"], f"Team over capacity ({state.load:.0%})."))
        if state.morale < 55:
            alerts.append((C["danger"], f"Morale is low ({state.morale:.0f})."))
        if state.pending:
            alerts.append((C["secondary"], f"{len(state.pending)} delayed effect(s) arriving next month."))
        if alerts:
            items = "".join(f'<div style="font-size:.76rem;padding:.35rem 0;color:{c}">● <span style="color:{C["text"]}">'
                            f'{esc(t)}</span></div>' for c, t in alerts)
            html_block(f'<div class="cm-card" style="padding:.7rem .85rem;margin-top:.9rem">'
                       f'<div class="cm-eyebrow" style="font-size:.62rem">Alerts</div>{items}</div>')
        mode_col = C["secondary"] if ai.mode == "LIVE" else C["muted"]
        html_block(f'<div style="margin-top:.9rem">{pill("AI BOARD: " + ("LIVE GROQ" if ai.mode == "LIVE" else "DEMO SIMULATION"), mode_col)}</div>')
        st.write("")
        st.button("Log out", key="nav_logout", on_click=logout, width="stretch")
