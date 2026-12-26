"""Executive Board: the boardroom experience."""
from __future__ import annotations

import streamlit as st

from components.agent_cards import idle_board
from components.styles import C, disclaimer, esc, html_block, page_header, pill, section
from services import ai_service
from services import game_service as gs
from views import proposal_builder
from views.decision_flow import flash, render_pending, render_result


def render(bundle: dict) -> None:
    s = bundle["state"]
    ai = ai_service.status()
    flash()
    mode = pill("LIVE GROQ · " + ai.model, C["secondary"]) if ai.mode == "LIVE" else pill("DEMO SIMULATION", C["muted"])
    page_header("Executive Board", "The Boardroom",
                "Five executives analyse the same proposal independently. They advise; you decide.", mode)
    if ai.mode != "LIVE":
        st.caption("No live AI: responses are deterministic, role-specific rules based on your company's numbers. "
                   + (f"Reason: {ai.last_error}" if ai.last_error else "Set GROQ_API_KEY to enable live Groq agents."))
    if render_result("boardroom"):
        return
    if render_pending(bundle, "boardroom"):
        return
    idle_board()
    scen = gs.current_scenario(s)
    section("Bring a proposal to the board", "crown")
    html_block(f'<div class="cm-card" style="margin-bottom:.8rem"><div class="cm-eyebrow">On the table · {esc(scen.title)}</div>'
               f'<div style="margin-top:.25rem">{esc(scen.situation)}</div></div>')
    if s.status == "INSOLVENT":
        st.error("The company is insolvent. Reset it in Settings to continue.")
        return
    proposal_builder.render(bundle, "boardroom", default_key="marketing", default_value=20_000,
                            default_reasoning="I want to spend $20,000 on marketing to counter the competitor's "
                                              "price reduction before we lose more customers.")
    disclaimer()
