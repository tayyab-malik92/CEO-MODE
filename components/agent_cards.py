"""Executive panel rendering for the boardroom."""
from __future__ import annotations

import streamlit as st

from agents.orchestrator import AGENT_BY_KEY, AGENTS
from agents.schemas import AgentResponse, BoardSummary
from components.styles import C, POSITION_COLORS, esc, html_block, icon, pill

SOURCE_LABEL = {"LIVE": ("LIVE AI", C["secondary"]), "DEMO": ("DEMO SIMULATION", C["muted"]),
                "FALLBACK": ("FALLBACK", C["highlight"])}


def _conf_bar(v: int, color: str) -> str:
    return (f'<div style="display:flex;justify-content:space-between;font-size:.72rem;color:{C["muted"]};margin-top:.7rem">'
            f'<span>CONFIDENCE</span><span class="cm-mono">{v}%</span></div>'
            f'<div class="cm-bar"><span style="width:{v}%;background:{color}"></span></div>')


def agent_card(r: AgentResponse) -> str:
    a = AGENT_BY_KEY[r.agent_key]
    pc = POSITION_COLORS[r.position]
    label = "CHALLENGE" if r.agent_key == "investor" and r.position == "CAUTION" else r.position
    src_txt, src_col = SOURCE_LABEL[r.source]
    q = (f'<div class="k">Key question</div><div class="body" style="color:{C["highlight"]}">'
         f'"{esc(r.key_question)}"</div>') if r.key_question else ""
    err = f'<div class="cm-muted" style="font-size:.7rem;margin-top:.4rem">Fallback reason: {esc(r.error)}</div>' if r.error else ""
    return f"""<div class="cm-agent" style="--ac:{a.color}">
      <div class="head"><div class="avatar">{icon(a.icon, 19, a.color)}</div>
        <div style="flex:1"><div class="name">{esc(a.name)}</div><div class="role">{esc(a.title)}</div></div></div>
      <div style="display:flex;gap:.35rem;margin-top:.7rem;flex-wrap:wrap">{pill(label, pc)}{pill(src_txt, src_col)}</div>
      <div class="persona">{esc(a.personality)}</div>
      <div class="body">{esc(r.reasoning)}</div>
      <div class="k">Main risk</div><div class="body">{esc(r.main_risk)}</div>
      <div class="k">Recommendation</div><div class="body">{esc(r.recommendation)}</div>
      {q}{_conf_bar(r.confidence_score, pc)}{err}</div>"""


def board_grid(responses: list[AgentResponse]) -> None:
    cols = st.columns(5)
    for col, r in zip(cols, responses):
        with col:
            html_block(agent_card(r))


def idle_board() -> None:
    cols = st.columns(5)
    for col, a in zip(cols, AGENTS):
        with col:
            html_block(f"""<div class="cm-agent" style="--ac:{a.color};opacity:.85">
              <div class="head"><div class="avatar">{icon(a.icon, 19, a.color)}</div>
              <div><div class="name">{esc(a.name)}</div><div class="role">{esc(a.title)}</div></div></div>
              <div class="persona">{esc(a.personality)}</div>
              <div class="k">Evaluates</div><div class="body cm-muted" style="font-size:.8rem">
              {'<br>'.join('· ' + esc(c) for c in a.criteria[:3])}</div>
              <div style="margin-top:.8rem">{pill('AWAITING PROPOSAL', C['muted'])}</div></div>""")


def summary_panel(s: BoardSummary) -> None:
    cons_color = {"BOARD BACKS THE PROPOSAL": C["secondary"], "BOARD MAJORITY OPPOSES": C["danger"],
                  "BOARD IS SPLIT": C["highlight"]}.get(s.consensus, C["highlight"])
    mode_color = C["secondary"] if s.mode == "LIVE AI" else (C["muted"] if s.mode == "DEMO SIMULATION" else C["highlight"])
    tally = "".join(
        f'<div style="flex:1;text-align:center;padding:.6rem;border-radius:10px;background:{col}12;border:1px solid {col}44">'
        f'<div class="cm-mono" style="font-size:1.6rem;font-weight:700;color:{col}">{n}</div>'
        f'<div class="cm-eyebrow" style="font-size:.64rem">{lbl}</div></div>'
        for n, lbl, col in [(s.support, "SUPPORT", C["secondary"]), (s.caution, "CAUTION", C["highlight"]),
                            (s.oppose, "OPPOSE", C["danger"])])
    dis = "".join(f"<li>{icon('zap', 15, C['highlight'])}<span>{esc(d)}</span></li>" for d in s.disagreements)
    html_block(f"""<div class="cm-card elev" style="border-color:{cons_color}55">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:.5rem">
        <div><div class="cm-eyebrow">Boardroom synthesis</div>
        <div style="font-size:1.25rem;font-weight:800;color:{cons_color};margin-top:.15rem">{esc(s.consensus)}</div></div>
        {pill(s.mode, mode_color)}</div>
      <div style="display:flex;gap:.6rem;margin:.9rem 0">{tally}</div>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:1rem">
        <div><div class="cm-eyebrow">Points of disagreement</div><ul class="cm-list">{dis}</ul></div>
        <div><div class="cm-eyebrow">Strongest financial objection</div><p style="font-size:.86rem">{esc(s.strongest_financial_objection)}</p>
             <div class="cm-eyebrow">Strongest growth argument</div><p style="font-size:.86rem">{esc(s.strongest_growth_argument)}</p></div>
        <div><div class="cm-eyebrow">Most important risk</div><p style="font-size:.86rem;color:{C['danger']}">{esc(s.most_important_risk)}</p>
             <div class="cm-eyebrow">The question you must answer</div>
             <p style="font-size:.95rem;font-weight:600;color:{C['highlight']}">"{esc(s.key_question)}"</p></div>
      </div></div>""")
