"""Proposal form shared by the Decision Center and the Executive Board."""
from __future__ import annotations

import streamlit as st

from agents.orchestrator import classify_custom
from components.styles import C, esc, html_block, pill
from engine import scenarios as sc
from services import game_service as gs
from views.decision_flow import start_proposal


def _value_input(opt: sc.Option, key: str, default=None):
    if opt.configurable == "pct":
        v = st.slider("Price reduction", int(opt.min_value * 100), int(opt.max_value * 100),
                      int((default if default is not None else opt.default) * 100), int(opt.step * 100),
                      format="%d%%", key=key)
        return v / 100
    if opt.configurable == "amount":
        label = "Monthly expense reduction ($)" if opt.key == "cost_cut" else "Investment amount ($)"
        return float(st.slider(label, int(opt.min_value), int(opt.max_value),
                               int(default if default is not None else opt.default), int(opt.step), key=key))
    if opt.configurable == "count":
        return float(st.slider("New hires", int(opt.min_value), int(opt.max_value), int(opt.default), 1, key=key))
    return 0.0


def render(bundle: dict, origin: str, default_key: str | None = None, default_value=None,
           default_reasoning: str = "") -> None:
    s = bundle["state"]
    scen = gs.current_scenario(s)
    opts = scen.options
    keys = [o.key for o in opts]
    idx = keys.index(default_key) if default_key in keys else 0
    choice = st.radio("Choose your response", keys, index=idx, key=f"{origin}_opt", horizontal=False,
                      format_func=lambda k: next(f"{o.letter}. {o.title}" for o in opts if o.key == k),
                      captions=[o.summary for o in opts])
    opt = next(o for o in opts if o.key == choice)
    action = None
    error = None
    if opt.key == "custom":
        desc = st.text_area("Describe your strategic action", max_chars=400, key=f"{origin}_custom_desc",
                            placeholder="e.g. Partner with two accounting platforms to bundle our product")
        suggestion = classify_custom(desc) if len(desc.strip()) >= 8 else None
        cats = list(sc.CUSTOM_CATEGORIES)
        if suggestion:
            html_block(f'<div style="margin:.2rem 0 .5rem">{pill("SUGGESTED: " + sc.CUSTOM_CATEGORIES[suggestion.category], C["primary"])} '
                       f'<span class="cm-muted" style="font-size:.8rem">{esc(suggestion.rationale)} ({suggestion.source})</span></div>')
        cat = st.selectbox("Action category (maps to approved simulation parameters)", cats,
                           index=cats.index(suggestion.category) if suggestion else 0,
                           format_func=lambda c: sc.CUSTOM_CATEGORIES[c], key=f"{origin}_custom_cat")
        if cat == "pricing":
            budget = st.slider("Price reduction", 5, 40, 15, 5, format="%d%%", key=f"{origin}_custom_pct") / 100
        elif cat == "hiring":
            budget = float(st.slider("New hires", 1, 3, 1, key=f"{origin}_custom_hires"))
        elif cat == "cost":
            budget = float(st.slider("Monthly expense reduction ($)", 500, int(s.expenses * 0.4), 1500, 100,
                                     key=f"{origin}_custom_cost"))
        else:
            budget = float(st.slider("Budget ($)", 1000, 25000, 8000, 500, key=f"{origin}_custom_budget"))
        if len(desc.strip()) < 8:
            error = "Describe the custom action (at least 8 characters)."
        else:
            action = sc.map_custom(cat, budget, desc.strip(), s)
    else:
        value = _value_input(opt, f"{origin}_val_{opt.key}", default_value if opt.key == default_key else None)
        action = sc.build_action(opt.key, value, s, scen)

    if action is not None:
        if action.immediate_cost > s.cash:
            error = f"This costs ${action.immediate_cost:,.0f} but only ${s.cash:,.0f} is available."
        html_block(f"""<div class="cm-card" style="padding:.7rem 1rem;margin:.4rem 0 .8rem;font-size:.84rem">
          <b>{esc(action.label)}</b> · immediate cost ${action.immediate_cost:,.0f} · recurring
          {action.recurring_expense_delta + action.hires * 1600:+,.0f}/month<br>
          <span class="cm-muted">{esc(' '.join(action.notes))}</span></div>""")
    reasoning = st.text_area("Your reasoning as CEO", value=default_reasoning, max_chars=1200, key=f"{origin}_reason",
                             placeholder="Why is this the right move? The board will challenge it.")
    if error:
        st.info(error)
    if st.button("Send proposal to the Executive Board", type="primary", key=f"{origin}_send",
                 disabled=action is None or error is not None or s.status == "INSOLVENT"):
        start_proposal(bundle, kind="scenario", scenario_key=scen.key, title=scen.title, situation=scen.situation,
                       action=action, market=scen.market, reasoning=reasoning.strip(), origin=origin)
        st.rerun()
