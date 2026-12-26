"""Login / signup / demo access."""
from __future__ import annotations

import streamlit as st

from components.sidebar import go, logo
from components.styles import html_block
from services import auth_service
from views.landing import enter_demo


def render() -> None:
    _, mid, _ = st.columns([1, 1.25, 1])
    with mid:
        html_block(f"""<div style="text-align:center;margin:2.2rem 0 1.2rem">{logo(44)}
          <div class="cm-title" style="margin-top:.6rem">Take the CEO seat</div>
          <p class="cm-sub">Sign in to continue your company, or create an account to found a new one.</p></div>""")
        tab_login, tab_signup = st.tabs(["Log in", "Create account"])
        with tab_login:
            with st.form("login_form", clear_on_submit=False):
                u = st.text_input("Username", max_chars=32)
                p = st.text_input("Password", type="password", max_chars=128)
                ok = st.form_submit_button("Log in", type="primary", width="stretch")
            if ok:
                try:
                    st.session_state["user_id"] = auth_service.login(u, p)
                    st.session_state["is_demo"] = False
                    st.session_state["page"] = "dashboard"
                    st.rerun()
                except auth_service.AuthError as exc:
                    st.error(str(exc))
            st.caption("Password recovery is not available in this build (no email service is connected).")
        with tab_signup:
            with st.form("signup_form", clear_on_submit=False):
                name = st.text_input("Your name", max_chars=60)
                u2 = st.text_input("Username", max_chars=32, help="3-32 letters, numbers, dot, dash or underscore")
                p1 = st.text_input("Password (min 8 characters)", type="password", max_chars=128)
                p2 = st.text_input("Confirm password", type="password", max_chars=128)
                ok2 = st.form_submit_button("Create account", type="primary", width="stretch")
            if ok2:
                try:
                    st.session_state["user_id"] = auth_service.signup(u2, name, p1, p2)
                    st.session_state["is_demo"] = False
                    st.session_state["display_name"] = name.strip()
                    st.session_state["page"] = "onboarding"
                    st.rerun()
                except auth_service.AuthError as exc:
                    st.error(str(exc))
        st.write("")
        c1, c2 = st.columns(2)
        with c1:
            st.button("Explore the demo instead", on_click=enter_demo, width="stretch")
        with c2:
            st.button("Back to home", on_click=go, args=("landing",), width="stretch")
