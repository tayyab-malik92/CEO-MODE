"""Public landing page."""
from __future__ import annotations

import streamlit as st

from agents.orchestrator import AGENTS
from components.sidebar import go, logo
from components.styles import C, esc, html_block, icon, pill
from database.seed import ensure_demo


def enter_demo() -> None:
    st.session_state["user_id"] = ensure_demo()
    st.session_state["is_demo"] = True
    st.session_state["page"] = "dashboard"


def _cta(prefix: str) -> None:
    _, a, b, _ = st.columns([1.2, 1, 1, 1.2])
    with a:
        st.button("START YOUR CEO JOURNEY", key=f"{prefix}_start", type="primary", on_click=go, args=("auth",),
                  width="stretch")
    with b:
        st.button("EXPLORE DEMO", key=f"{prefix}_demo", on_click=enter_demo, width="stretch")


def render() -> None:
    html_block(f"""<div style="display:flex;justify-content:space-between;align-items:center;padding:.2rem 0">
      <div style="display:flex;align-items:center;gap:.6rem">{logo(28)}<span style="font-weight:800;letter-spacing:.08em">
      CEO MODE</span></div><span class="cm-eyebrow">Startup · Leadership · Multi-agent simulator</span></div>""")

    html_block("""<div class="lp-hero"><span class="lp-tag">YOUR AMBITION. YOUR COMPANY. YOUR DECISIONS.</span>
      <h1>EVERYONE WANTS TO BE CEO.<br><span>ARE YOU READY TO BE ONE?</span></h1>
      <p>Build your company. Lead your team. Make the decisions. Discover what it actually takes to survive.</p></div>""")
    _cta("hero")

    # Live boardroom preview (illustrative, labelled)
    st.write("")
    rows = [("cfo", "OPPOSE", "That's 40% of our cash. Show me the return."),
            ("cmo", "SUPPORT", "Acquisition is weakening. We have to fight back."),
            ("cto", "CAUTION", "Can the product handle the traffic you're about to buy?"),
            ("coo", "CAUTION", "The team is already near capacity."),
            ("investor", "CHALLENGE", "What evidence supports that acquisition cost?")]
    colors = {"SUPPORT": C["secondary"], "OPPOSE": C["danger"], "CAUTION": C["highlight"], "CHALLENGE": C["highlight"]}
    by = {a.key: a for a in AGENTS}
    lines = "".join(
        f"""<div style="display:flex;gap:.8rem;align-items:center;padding:.55rem 0;border-bottom:1px solid {C['border']}">
          {icon(by[k].icon, 16, by[k].color)}<span style="width:170px;color:{by[k].color};font-weight:600">{esc(by[k].title.split(',')[0])}</span>
          <span style="width:92px">{pill(p, colors[p])}</span><span style="color:{C['text']}">"{esc(t)}"</span></div>"""
        for k, p, t in rows)
    html_block(f"""<div class="lp-terminal" style="max-width:980px;margin:2.2rem auto 0">
      <div style="display:flex;justify-content:space-between;color:{C['muted']};font-size:.74rem;margin-bottom:.6rem">
      <span>BOARDROOM · MONTH 1 · NOVA TECH</span><span>ILLUSTRATIVE PREVIEW</span></div>
      <div style="color:{C['highlight']};margin-bottom:.4rem">CEO &gt; "I want to spend $20,000 on marketing to counter the competitor's price cut."</div>
      {lines}
      <div style="margin-top:.7rem;color:{C['secondary']}">ENGINE &gt; cash $50,000 → $26,425 · customers 120 → 193 · runway recalculated</div></div>""")

    html_block('<div class="cm-section" style="margin-top:3rem">How the simulator works</div>')
    steps = [("01", "Found your company", "Pick an industry and a strategy. Start with $50,000, five people and 120 pilot customers."),
             ("02", "Face a real dilemma", "A competitor slashes prices. A CTO quits. An investor says no."),
             ("03", "Consult your board", "Five AI executives analyse your proposal independently, and they disagree."),
             ("04", "Make the call", "You decide. A Python engine calculates the consequences. No hand-waving."),
             ("05", "Face the mirror", "Your CEO Report reveals what your decisions say about you.")]
    cols = st.columns(5)
    for col, (n, t, d) in zip(cols, steps):
        with col:
            html_block(f'<div class="lp-step"><div class="n">{n}</div><h4>{t}</h4><p>{d}</p></div>')

    html_block('<div class="cm-section" style="margin-top:2.6rem">Your AI executive board</div>')
    cols = st.columns(5)
    for col, a in zip(cols, AGENTS):
        with col:
            html_block(f"""<div class="cm-agent" style="--ac:{a.color}"><div class="head"><div class="avatar">
              {icon(a.icon, 19, a.color)}</div><div><div class="name">{esc(a.title.split(',')[0])}</div>
              <div class="role">{esc(a.name)}</div></div></div><div class="persona">{esc(a.personality)}</div>
              <div class="body cm-muted" style="font-size:.8rem">{'<br>'.join('· ' + esc(c) for c in a.criteria[:3])}</div></div>""")

    html_block('<div class="cm-section" style="margin-top:2.6rem">What makes it different</div>')
    feats = [("cpu", "Real multi-agent orchestration", "Five specialised agents run concurrently on the same context, and their responses are validated with Pydantic."),
             ("activity", "A real decision engine", "Cash, revenue, churn, morale and runway are computed by deterministic Python formulas and stored in SQLite."),
             ("alert-triangle", "Crises & investor pitches", "Handle a CTO resignation, a funding rejection or an outage, then pitch a demanding investor."),
             ("award", "Levels and the Reality Check", "Earn XP for measurable milestones. Get a leadership profile built from your actual choices.")]
    cols = st.columns(4)
    for col, (ic, t, d) in zip(cols, feats):
        with col:
            html_block(f'<div class="lp-step">{icon(ic, 22, C["primary"])}<h4>{t}</h4><p>{d}</p></div>')

    html_block(f"""<div class="cm-banner" style="text-align:center;margin-top:3rem;padding:2.4rem 1rem">
      <div class="cm-eyebrow">The title is easy</div>
      <div style="font-size:2rem;font-weight:800;letter-spacing:-.03em;margin:.4rem 0">The decisions are not.</div>
      <p class="cm-sub">Runs fully offline in demo mode. Connect Groq for live AI executives.</p></div>""")
    st.write("")
    _cta("bottom")
    html_block("""<div class="lp-footer">CEO MODE · AI-powered startup & leadership simulator<br>
      All companies, figures and outcomes are fictional simulation results, not predictions or financial advice.</div>""")
