"""CEO MODE entry point and router.  Run with:  streamlit run app.py"""
from __future__ import annotations

import logging

import streamlit as st

st.set_page_config(page_title="CEO MODE · Startup Leadership Simulator", page_icon="assets/logo.svg",
                   layout="wide", initial_sidebar_state="expanded")

from components.sidebar import PROTECTED, render_sidebar  # noqa: E402
from components.styles import inject_css  # noqa: E402
from database.connection import init_db  # noqa: E402
from database import repository as repo  # noqa: E402
from services import game_service as gs  # noqa: E402
from views import (auth, boardroom, ceo_report, company, crisis_room, dashboard, decisions,  # noqa: E402
                   investor_pitch, landing, onboarding, settings)

log = logging.getLogger("ceo_mode")

ROUTES = {
    "landing": landing.render, "auth": auth.render, "onboarding": onboarding.render,
    "dashboard": dashboard.render, "company": company.render, "boardroom": boardroom.render,
    "decisions": decisions.render, "crisis": crisis_room.render, "pitch": investor_pitch.render,
    "report": ceo_report.render, "settings": settings.render,
}


def main() -> None:
    init_db()
    inject_css()
    ss = st.session_state
    ss.setdefault("page", "landing")
    page = ss["page"] if ss["page"] in ROUTES else "landing"

    user_id = ss.get("user_id")
    if user_id is not None and repo.get_user(user_id) is None:  # stale session after a DB reset
        ss.clear()
        ss["page"] = page = "landing"
        user_id = None

    if page in PROTECTED and user_id is None:
        ss["page"] = page = "auth"

    if user_id is None:
        st.html("<style>section[data-testid='stSidebar']{display:none}</style>")
        ROUTES[page]()
        return

    bundle = gs.company_bundle(user_id)
    if bundle is None:
        if page != "onboarding":
            ss["page"] = page = "onboarding"
        st.html("<style>section[data-testid='stSidebar']{display:none}</style>")
        onboarding.render()
        return

    if page in ("landing", "auth", "onboarding"):
        ss["page"] = page = "dashboard"
    render_sidebar(bundle["company"], bundle["state"])
    try:
        ROUTES[page](bundle)
    except Exception:  # noqa: BLE001 - show a friendly error instead of a stack trace
        log.exception("Page %s failed", page)
        st.error("Something went wrong rendering this screen. Your company data is safe in the database. "
                 "Try another section or reload the page.")


main()
