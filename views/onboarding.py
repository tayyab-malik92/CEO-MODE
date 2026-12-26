"""CEO onboarding and company creation."""
from __future__ import annotations

import streamlit as st

from components.metric_cards import metric_card, metric_row
from components.sidebar import logout
from components.styles import C, html_block, page_header, section
from database import repository as repo
from engine import assumptions as A
from engine.financial_model import format_runway, money, runway_months
from engine.simulation import initial_state

INDUSTRIES = ["AI & Technology", "Healthcare", "FinTech", "EdTech", "E-commerce", "Climate Tech"]
STRATEGIES = {
    "Aggressive Growth": "Spend to win the market fast. Highest upside, shortest runway.",
    "Sustainable Growth": "Grow at the pace revenue allows. Balanced risk and reward.",
    "Product First": "Make the product exceptional before scaling acquisition.",
    "Capital Preservation": "Protect cash above all and extend runway while you find fit.",
}


def render(_bundle=None) -> None:
    user = repo.get_user(st.session_state["user_id"])
    page_header("CEO onboarding", "Welcome to the CEO seat",
                "You're about to found a fictional startup. These are your starting assumptions.")
    rw = runway_months(A.STARTING_CASH, A.STARTING_EXPENSES)
    metric_row([
        metric_card("Starting capital", money(A.STARTING_CASH), None, "flat", C["secondary"], "landmark"),
        metric_card("Employees", str(A.STARTING_EMPLOYEES), None, "flat", C["primary"], "users"),
        metric_card("Pilot customers", str(A.STARTING_CUSTOMERS), "Free pilot in month 1", "flat", C["primary"], "target"),
        metric_card("Monthly expenses", money(A.STARTING_EXPENSES), None, "flat", C["highlight"], "file-text"),
        metric_card("Runway", format_runway(rw), "cash ÷ net burn", "flat", C["secondary"], "shield"),
    ])
    section("Found your company", "building")
    with st.form("onboarding"):
        c1, c2 = st.columns(2)
        with c1:
            ceo = st.text_input("CEO name", value=(user["display_name"] if user else ""), max_chars=60)
            industry = st.selectbox("Industry", INDUSTRIES)
        with c2:
            name = st.text_input("Startup name", max_chars=40, placeholder="e.g. Lumen Health")
            strategy = st.radio("Starting strategy", list(STRATEGIES), horizontal=False,
                                captions=list(STRATEGIES.values()))
        desc = st.text_area("Startup description", max_chars=400, placeholder="What does your company do, and for whom?")
        ok = st.form_submit_button("Found the company", type="primary")
    if ok:
        errs = []
        if not 2 <= len(name.strip()) <= 40:
            errs.append("Startup name must be 2-40 characters.")
        if not 2 <= len(ceo.strip()) <= 60:
            errs.append("CEO name must be 2-60 characters.")
        if len(desc.strip()) < 10:
            errs.append("Describe the startup in at least 10 characters.")
        if errs:
            for e in errs:
                st.error(e)
        else:
            repo.create_company(st.session_state["user_id"], name.strip(), ceo.strip(), industry, desc.strip(),
                                strategy, initial_state())
            st.session_state["page"] = "dashboard"
            st.session_state["flash"] = f"{name.strip()} is live. Your first decision is waiting."
            st.rerun()
    html_block(f'<p class="cm-muted" style="font-size:.78rem;margin-top:1rem">Starting values are fictional '
               f'simulation assumptions. Paid billing at {money(A.LIST_PRICE)}/customer/month starts after the pilot month.</p>')
    st.button("Log out", on_click=logout)
