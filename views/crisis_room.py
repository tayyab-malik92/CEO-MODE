"""Crisis Room: three predefined, fully playable crises."""
from __future__ import annotations

import json

import streamlit as st

from components.styles import C, disclaimer, esc, html_block, icon, page_header, pill, section
from database import repository as repo
from engine import scenarios as sc
from views.decision_flow import flash, render_pending, render_result, start_proposal

SEV = {"CRITICAL": C["danger"], "HIGH": C["highlight"], "MEDIUM": C["primary"]}


def render(bundle: dict) -> None:
    s, company = bundle["state"], bundle["company"]
    flash()
    page_header("Crisis Room", "When things go wrong",
                "Crises don't advance the main scenario. They test how you lead under pressure.")
    if render_result("crisis"):
        return
    if render_pending(bundle, "crisis"):
        return
    if s.status == "INSOLVENT":
        st.error("The company is insolvent. Reset it in Settings to continue.")
        return

    keys = [c.key for c in sc.CRISES]
    ck = st.radio("Select a crisis", keys, horizontal=True, key="crisis_pick",
                  format_func=lambda k: sc.CRISIS_BY_KEY[k].title)
    crisis = sc.CRISIS_BY_KEY[ck]
    impacts = "".join(f"<li>{icon('alert-triangle', 14, SEV[crisis.severity])}<span>{esc(i)}</span></li>"
                      for i in crisis.business_impact)
    html_block(f"""<div class="cm-card elev" style="border-color:{SEV[crisis.severity]}66">
      <div style="display:flex;gap:.4rem">{pill('CRISIS', C['danger'])}{pill('SEVERITY ' + crisis.severity, SEV[crisis.severity])}</div>
      <div style="font-size:1.45rem;font-weight:800;margin:.45rem 0 .2rem">{esc(crisis.title)}</div>
      <p style="margin:0 0 .6rem">{esc(crisis.description)}</p>
      <div class="cm-eyebrow">Business impact if unmitigated</div><ul class="cm-list">{impacts}</ul></div>""")

    section("Available responses", "shield")
    resp_keys = [r.key for r in crisis.responses]
    rk = st.radio("Your response", resp_keys, key=f"crisis_resp_{ck}",
                  format_func=lambda k: next(r.title for r in crisis.responses if r.key == k),
                  captions=[f"{r.summary}  ·  Championed by the {r.lead_agent.upper()}" for r in crisis.responses])
    action = sc.build_crisis_action(ck, rk, s)
    reasoning = st.text_area("Your reasoning as CEO", max_chars=1000, key=f"crisis_reason_{ck}",
                             placeholder="How will you lead through this?")
    afford = action.immediate_cost <= s.cash
    if not afford:
        st.info(f"This response costs ${action.immediate_cost:,.0f} but only ${s.cash:,.0f} is available.")
    if st.button("Get executive recommendations", type="primary", disabled=not afford, key="crisis_send"):
        start_proposal(bundle, kind="crisis", scenario_key=ck, title=f"CRISIS: {crisis.title}",
                       situation=crisis.description + " Impact: " + "; ".join(crisis.business_impact),
                       action=action, market=crisis.market, reasoning=reasoning.strip(), severity=crisis.severity,
                       origin="crisis")
        st.rerun()

    hist = repo.crisis_history(company["id"])
    section("Crisis history", "file-text")
    if not hist:
        html_block('<div class="cm-empty">No crises handled yet.</div>')
    else:
        rows = ""
        for h in hist:
            b, a = json.loads(h["before_json"]), json.loads(h["after_json"])
            rows += (f"<tr><td>M{b['month']}</td><td>{esc(sc.CRISIS_BY_KEY[h['crisis_key']].title)}</td>"
                     f"<td>{esc(h['title'])}</td><td class='num'>${b['cash']:,.0f} → ${a['cash']:,.0f}</td>"
                     f"<td class='num'>{b['morale']:.0f} → {a['morale']:.0f}</td></tr>")
        html_block(f'<div class="cm-card"><table class="cm-table"><thead><tr><th>Month</th><th>Crisis</th><th>Response</th>'
                   f'<th style="text-align:right">Cash</th><th style="text-align:right">Morale</th></tr></thead>'
                   f'<tbody>{rows}</tbody></table></div>')
    disclaimer()
