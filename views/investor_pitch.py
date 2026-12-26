"""Investor Pitch Room."""
from __future__ import annotations

import streamlit as st

from components.metric_cards import progress_bar
from components.styles import C, disclaimer, esc, html_block, icon, page_header, pill, section
from database import repository as repo
from engine import progression
from services import game_service as gs

VERDICT_COLOR = {"PROMISING": C["secondary"], "NEEDS REVISION": C["highlight"], "NOT CONVINCING YET": C["danger"]}
FIELDS = [("problem", "Problem", "What painful problem do you solve, and for whom?"),
          ("solution", "Solution", "How does your product solve it?"),
          ("target_market", "Target market", "Who buys, and how many of them are there?"),
          ("business_model", "Business model", "How do you make money?"),
          ("traction", "Current traction", "Customers, revenue, growth so far"),
          ("funding", "Funding requirement", "How much, and what milestones does it buy?"),
          ("growth_strategy", "Growth strategy", "How will you acquire and keep customers?")]


def _result(r: dict, source: str) -> None:
    vc = VERDICT_COLOR[r["verdict"]]
    src = {"LIVE": ("LIVE AI · Groq", C["secondary"]), "DEMO": ("DEMO SIMULATION", C["muted"]),
           "FALLBACK": ("FALLBACK (AI unavailable)", C["highlight"])}[source]
    html_block(f"""<div class="cm-banner" style="border-color:{vc}66"><div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:.5rem">
      <div><div class="cm-eyebrow">Simulated investor feedback · Victoria Hale</div>
      <div style="font-size:1.8rem;font-weight:800;color:{vc}">{r['verdict']}</div></div>
      <div style="text-align:right"><div class="cm-mono" style="font-size:2.4rem;font-weight:700">{r['score']}<span class="cm-muted" style="font-size:1rem">/100</span></div>
      {pill(src[0], src[1])}</div></div>
      <p class="cm-muted" style="font-size:.78rem;margin:.4rem 0 0">This is simulated feedback, not an evaluation by a real investor.</p></div>""")
    st.write("")
    cols = st.columns(5)
    dims = [("Problem clarity", "problem_clarity"), ("Market opportunity", "market_opportunity"),
            ("Business model", "business_model"), ("Financial sustainability", "financial_sustainability"),
            ("Execution strategy", "execution_strategy")]
    for col, (label, k) in zip(cols, dims):
        d = r[k]
        c = C["secondary"] if d["score"] >= 70 else (C["highlight"] if d["score"] >= 50 else C["danger"])
        with col:
            html_block(f'<div class="cm-card"><div class="cm-eyebrow" style="font-size:.64rem">{label}</div>'
                       f'<div class="cm-mono" style="font-size:1.4rem;font-weight:700;color:{c}">{d["score"]}</div>'
                       f'{progress_bar(d["score"] / 100, c)}<div style="font-size:.8rem;margin-top:.5rem">{esc(d["comment"])}</div></div>')
    st.write("")
    c1, c2 = st.columns(2)
    blocks = [("Strengths", r["strengths"], C["secondary"], "check"), ("Weaknesses", r["weaknesses"], C["danger"], "alert-triangle"),
              ("Difficult investor questions", r["questions"], C["highlight"], "briefcase"),
              ("Recommended improvements", r["improvements"], C["primary"], "trending-up")]
    for i, (title, items, col, ic) in enumerate(blocks):
        with (c1 if i % 2 == 0 else c2):
            li = "".join(f"<li>{icon(ic, 15, col)}<span>{esc(x)}</span></li>" for x in items)
            html_block(f'<div class="cm-card" style="margin-bottom:1rem"><h4>{title}</h4><ul class="cm-list">{li}</ul></div>')


def render(bundle: dict) -> None:
    company, s = bundle["company"], bundle["state"]
    page_header("Investor Pitch Room", "Pitch Victoria Hale",
                "A demanding simulated investor scores your pitch on five dimensions, using your real simulated metrics.")
    last = st.session_state.get("pitch_result")
    if last and last.get("company_id") == company["id"]:
        _result(last["result"], last["source"])
        for k in last.get("unlocked", []):
            st.success(f"Achievement unlocked: {progression.MISSION_BY_KEY[k].title}")
        if st.button("Pitch again"):
            st.session_state.pop("pitch_result", None)
            st.rerun()
    else:
        html_block(f'<div class="cm-card" style="margin-bottom:1rem;font-size:.86rem">Your simulated numbers the investor will '
                   f'see: cash ${s.cash:,.0f} · revenue ${s.revenue:,.0f}/mo · expenses ${s.expenses:,.0f}/mo · '
                   f'{s.customers} customers · runway {esc(s.runway_label)}</div>')
        with st.form("pitch"):
            name = st.text_input("Startup name", value=company["name"], max_chars=40)
            vals = {}
            c1, c2 = st.columns(2)
            for i, (k, label, ph) in enumerate(FIELDS):
                with (c1 if i % 2 == 0 else c2):
                    default = company["description"] if k == "solution" else ""
                    if k == "traction":
                        default = f"{s.customers} customers, ${s.revenue:,.0f} monthly revenue in month {s.month}"
                    vals[k] = st.text_area(label, value=default, placeholder=ph, max_chars=600, height=90)
            go = st.form_submit_button("Pitch to the investor", type="primary")
        if go:
            missing = [label for k, label, _ in FIELDS if len(vals[k].strip()) < 5]
            if missing:
                st.error("Please complete: " + ", ".join(missing))
            else:
                with st.spinner("Victoria is reading your pitch..."):
                    out = gs.evaluate_pitch(company["id"], {"startup_name": name, **vals}, s)
                st.session_state["pitch_result"] = {**out, "company_id": company["id"]}
                st.rerun()

    hist = repo.investor_evaluations(company["id"])
    if hist:
        section("Pitch history", "file-text")
        rows = "".join(f"<tr><td>{esc(h['created_at'])}</td><td>{pill(h['verdict'], VERDICT_COLOR[h['verdict']])}</td>"
                       f"<td class='num'>{h['score']}</td><td>{esc(h['source'])}</td></tr>" for h in hist[:8])
        html_block(f'<div class="cm-card"><table class="cm-table"><thead><tr><th>When</th><th>Verdict</th>'
                   f'<th style="text-align:right">Score</th><th>Source</th></tr></thead><tbody>{rows}</tbody></table></div>')
    disclaimer()
