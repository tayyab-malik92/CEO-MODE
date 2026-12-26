"""Settings: AI configuration status and company reset."""
from __future__ import annotations

import streamlit as st

from components.styles import C, html_block, page_header, pill, section
from database import repository as repo
from database.seed import DEMO_USERNAME, reset_demo
from services import ai_service


def _clear_flow() -> None:
    for k in ("flow", "last_result", "pitch_result"):
        st.session_state.pop(k, None)


def render(bundle: dict) -> None:
    company = bundle["company"]
    user = repo.get_user(st.session_state["user_id"])
    page_header("Settings", "Configuration", f"Signed in as {user['display_name']} ({user['username']})")

    section("AI executive board", "cpu")
    ai = ai_service.status()
    mode = pill("LIVE GROQ", C["secondary"]) if ai.mode == "LIVE" else pill("DEMO SIMULATION", C["muted"])
    html_block(f"""<div class="cm-card"><div style="display:flex;justify-content:space-between;align-items:center">
      <div><div style="font-weight:700">Mode</div><div class="cm-muted" style="font-size:.84rem">
      API key configured: {'yes' if ai.configured else 'no'} · Model: {ai.model} · Calls: {ai.calls} · Failures: {ai.failures}</div></div>
      {mode}</div>
      {f'<div style="color:{C["highlight"]};font-size:.84rem;margin-top:.5rem">Last error: {ai.last_error}</div>' if ai.last_error else ''}
      <div class="cm-muted" style="font-size:.8rem;margin-top:.6rem">Set GROQ_API_KEY and GROQ_MODEL in the .env file on the
      server, then restart. The key is only used by the Python backend and is never sent to the browser.</div></div>""")
    if st.button("Test Groq connection"):
        with st.spinner("Contacting Groq..."):
            ok, msg = ai_service.test_connection()
        (st.success if ok else st.warning)(msg)

    section("Company", "building")
    is_demo = user["username"] == DEMO_USERNAME
    st.write("Resetting deletes this company's decisions, history, pitches and achievements. This cannot be undone.")
    confirm = st.checkbox(f"I understand. Reset {company['name']}.", key="reset_confirm")
    if st.button("Reset demo company" if is_demo else "Delete company and start over", disabled=not confirm):
        _clear_flow()
        if is_demo:
            reset_demo()
            st.session_state["flash"] = "Demo company reset to its starting state."
            st.session_state["page"] = "dashboard"
        else:
            repo.delete_company_for_user(user["id"])
            st.session_state["page"] = "onboarding"
        st.session_state.pop("reset_confirm", None)
        st.rerun()
