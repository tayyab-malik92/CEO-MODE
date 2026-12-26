"""Headless UI journey using Streamlit's AppTest: the official demo path plus every screen."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def _btn(at, label):
    for b in at.button:
        if b.label == label:
            return b
    raise AssertionError(f"Button {label!r} not found. Have: {[b.label for b in at.button]}")


def _text(at) -> str:
    return " ".join(m.value for m in at.markdown)


def _no_errors(at):
    assert not at.exception, [e.value for e in at.exception]
    assert not [e for e in at.error if "Something went wrong" in e.value]


def test_full_demo_journey():
    at = AppTest.from_file(APP, default_timeout=60).run()
    _no_errors(at)
    assert "ARE YOU READY TO BE ONE?" in _text(at)

    _btn(at, "EXPLORE DEMO").click().run()
    _no_errors(at)
    assert "NOVA TECH" in _text(at) and "$50,000" in _text(at) and "6.2 months" in _text(at)

    # Executive Board: default proposal is $20,000 marketing
    _btn(at, "Executive Board").click().run()
    _no_errors(at)
    _btn(at, "Send proposal to the Executive Board").click().run()
    _no_errors(at)
    t = _text(at)
    assert "OPPOSE" in t and "SUPPORT" in t and "CAUTION" in t and "DEMO SIMULATION" in t
    assert "Boardroom synthesis" in t

    _btn(at, "Approve and execute decision").click().run()
    _no_errors(at)
    t = _text(at)
    assert "Before and after" in t and "$26,425" in t

    _btn(at, "Back to Command Center").click().run()
    _no_errors(at)
    assert "Month 2" in _text(at) or "MONTH 2" in _text(at)

    # Crisis Room: play CTO resignation (default first response)
    _btn(at, "Crisis Room").click().run()
    _no_errors(at)
    _btn(at, "Get executive recommendations").click().run()
    _no_errors(at)
    _btn(at, "Approve and execute decision").click().run()
    _no_errors(at)
    assert "Before and after" in _text(at)

    # Investor pitch
    _btn(at, "Investor Pitch").click().run()
    _no_errors(at)
    for ta in at.text_area:
        if len(ta.value) < 5:
            ta.set_value("A specific answer with 40,000 target companies and $25 per month pricing")
    _btn(at, "Pitch to the investor").click().run()
    _no_errors(at)
    assert "Simulated investor feedback" in _text(at)

    # Report and remaining screens
    for page in ["CEO Report", "My Company", "Decision Center", "Settings", "Command Center"]:
        _btn(at, page).click().run()
        _no_errors(at)
    _btn(at, "CEO Report").click().run()
    assert "Reality check" in _text(at) and "CEO personality" in _text(at)


def test_protected_pages_require_login_and_signup_flow():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.session_state["page"] = "dashboard"
    at.run()
    _no_errors(at)
    assert "Take the CEO seat" in _text(at)
    # Sign up -> onboarding -> company
    at.text_input[2].set_value("Jordan")
    at.text_input[3].set_value("jordan_ceo")
    at.text_input[4].set_value("password123")
    at.text_input[5].set_value("password123")
    _btn(at, "Create account").click().run()
    _no_errors(at)
    assert "Welcome to the CEO seat" in _text(at)
    at.text_input[1].set_value("Lumen Health")
    at.text_area[0].set_value("Remote monitoring for clinics")
    _btn(at, "Found the company").click().run()
    _no_errors(at)
    assert "Lumen Health" in _text(at)
