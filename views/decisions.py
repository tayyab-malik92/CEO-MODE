"""Decision Center: the scenario gameplay loop."""
from __future__ import annotations

import streamlit as st

from components.styles import C, disclaimer, esc, html_block, page_header, pill, section
from database import repository as repo
from services import game_service as gs
from views import proposal_builder
from views.decision_flow import flash, render_pending, render_result


def render(bundle: dict) -> None:
    s = bundle["state"]
    flash()
    page_header("Decision Center", "Make the call", f"Month {s.month} · Cash ${s.cash:,.0f} · Runway {s.runway_label}")
    if render_result("decisions"):
        return
    scen = gs.current_scenario(s)
    html_block(f"""<div class="cm-banner"><div style="display:flex;gap:.4rem">{pill(scen.kicker, C['highlight'])}
      {pill('SEVERITY ' + scen.severity, C['danger'] if scen.severity == 'HIGH' else C['highlight'])}</div>
      <div style="font-size:1.5rem;font-weight:800;margin:.5rem 0 .3rem">{esc(scen.title)}</div>
      <p style="margin:0;font-size:1rem">{esc(scen.situation)}</p></div>""")
    if s.status == "INSOLVENT":
        st.error("The company is insolvent. Reset it in Settings to play again.")
        return
    if render_pending(bundle, "decisions"):
        return
    section("Your options", "target")
    proposal_builder.render(bundle, "decisions", default_key="marketing")

    hist = repo.decisions(bundle["company"]["id"])
    if hist:
        section("Decision history", "file-text")
        rows = "".join(
            f"<tr><td>M{d['month']}</td><td>{esc(d['title'])}</td><td>{esc(d['kind'])}</td>"
            f"<td class='num'>${d['before']['cash']:,.0f} → ${d['after']['cash']:,.0f}</td>"
            f"<td class='num'>{d['before']['customers']} → {d['after']['customers']}</td>"
            f"<td>{esc((d.get('board') or {}).get('consensus', '—'))}</td></tr>" for d in reversed(hist))
        html_block(f'<div class="cm-card"><table class="cm-table"><thead><tr><th>Month</th><th>Decision</th><th>Type</th>'
                   f'<th style="text-align:right">Cash</th><th style="text-align:right">Customers</th><th>Board</th></tr>'
                   f'</thead><tbody>{rows}</tbody></table></div>')
    disclaimer()
