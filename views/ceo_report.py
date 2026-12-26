"""CEO Report & Reality Check."""
from __future__ import annotations

import streamlit as st

from components import charts
from components.metric_cards import metric_card, metric_row, progress_bar
from components.sidebar import go
from components.styles import C, disclaimer, esc, html_block, icon, page_header, section
from engine.financial_model import money
from services.report_service import build_report


def _list(title: str, items: list[str], col: str, ic: str, empty: str) -> str:
    li = "".join(f"<li>{icon(ic, 15, col)}<span>{esc(x)}</span></li>" for x in items) or \
        f'<li class="cm-muted">{esc(empty)}</li>'
    return f'<div class="cm-card" style="margin-bottom:1rem"><h4>{title}</h4><ul class="cm-list">{li}</ul></div>'


def render(bundle: dict) -> None:
    rep = build_report(bundle["company"]["id"])
    start, end, decs = rep["start"], rep["end"], rep["decisions"]
    page_header("CEO Performance Report", "The Reality Check",
                f"Built from {len(decs)} recorded decision(s). Scores are formulas, not opinions.")
    if not decs:
        html_block(f'<div class="cm-empty">{icon("file-text", 28, C["muted"])}<div style="margin-top:.5rem;font-size:1rem">'
                   f'No decisions yet. A CEO title without decisions is just a title.</div></div>')
        st.write("")
        st.button("Make your first decision", type="primary", on_click=go, args=("decisions",))
        return

    html_block(f"""<div class="cm-banner" style="padding:1.8rem 1.8rem">
      <div class="cm-eyebrow">Your CEO personality</div>
      <div style="font-size:2.3rem;font-weight:800;letter-spacing:-.03em;margin:.2rem 0">{esc(rep['personality'])}</div>
      <div style="font-size:1.02rem">{esc(rep['personality_desc'])}</div>
      <div class="cm-muted" style="font-size:.85rem;margin-top:.4rem">Why: {esc(rep['personality_reason'])} ·
      Overall score {rep['overall']:.0f}/100</div></div>""")

    section("Reality check", "zap")
    obs = "".join(f'<li>{icon("zap", 16, C["highlight"])}<span style="font-size:.98rem">{esc(o)}</span></li>'
                  for o in rep["reality"])
    html_block(f'<div class="cm-card elev"><ul class="cm-list">{obs}</ul></div>')

    section("Start vs now", "activity")
    def d(a, b, m=False):
        diff = b - a
        return (f"{'+' if diff >= 0 else '-'}${abs(diff):,.0f}" if m else f"{diff:+,.0f}"), ("up" if diff >= 0 else "down")
    metric_row([
        metric_card("Cash", money(end.cash), *d(start.cash, end.cash, True), C["secondary"], "landmark"),
        metric_card("Monthly revenue", money(end.revenue), *d(start.revenue, end.revenue, True), C["primary"], "trending-up"),
        metric_card("Customers", str(end.customers), *d(start.customers, end.customers), C["primary"], "target"),
        metric_card("Morale", f"{end.morale:.0f}", *d(start.morale, end.morale), C["highlight"], "users"),
        metric_card("Health", f"{end.health:.0f}", *d(start.health, end.health), C["secondary"], "heart"),
    ])

    section("Leadership scores", "award")
    c1, c2 = st.columns([1, 1.1])
    with c1:
        charts.radar(rep["scores"])
    with c2:
        rows = ""
        for k, v in rep["scores"].items():
            col = C["secondary"] if v >= 70 else (C["highlight"] if v >= 50 else C["danger"])
            rows += (f'<div style="padding:.5rem 0;border-bottom:1px solid {C["border"]}"><div style="display:flex;'
                     f'justify-content:space-between;font-weight:600;font-size:.88rem"><span>{k}</span>'
                     f'<span class="cm-mono" style="color:{col}">{v:.0f}</span></div>{progress_bar(v / 100, col)}'
                     f'<div class="cm-muted" style="font-size:.74rem;margin-top:.25rem">{esc(rep["notes"][k])}</div></div>')
        html_block(f'<div class="cm-card">{rows}</div>')

    section("Best and worst decisions", "target")
    c1, c2 = st.columns(2)
    for col, label, dd, color in [(c1, "Best decision", rep["best"], C["secondary"]),
                                  (c2, "Worst decision", rep["worst"], C["danger"])]:
        with col:
            if dd:
                html_block(f"""<div class="cm-card" style="border-left:3px solid {color}"><div class="cm-eyebrow">{label}</div>
                  <div style="font-weight:700;font-size:1.05rem;margin:.2rem 0">M{dd['month']}: {esc(dd['title'])}</div>
                  <div class="cm-muted" style="font-size:.84rem">Cash ${dd['before']['cash']:,.0f} → ${dd['after']['cash']:,.0f} ·
                  Customers {dd['before']['customers']} → {dd['after']['customers']} · Health {dd['before']['health']:.0f} →
                  {dd['after']['health']:.0f}</div></div>""")
            else:
                html_block(f'<div class="cm-empty">{label}: needs at least two decisions to compare.</div>')

    st.write("")
    c1, c2 = st.columns(2)
    with c1:
        html_block(_list("Financial mistakes", rep["mistakes"], C["danger"], "alert-triangle", "No major financial mistakes recorded."))
        html_block(_list("Lessons learned", rep["lessons"], C["primary"], "file-text", ""))
    with c2:
        html_block(_list("Strategic strengths", rep["strengths"], C["secondary"], "check", "No standout wins yet."))
        html_block(_list("Areas for improvement", rep["improve"], C["highlight"], "trending-up", ""))
    disclaimer()
