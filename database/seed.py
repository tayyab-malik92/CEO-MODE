"""Demo identity and NOVA TECH seed / reset."""
from __future__ import annotations

import secrets

from database import repository as repo
from engine.simulation import initial_state
from services import auth_service

DEMO_USERNAME = "demo_ceo"
DEMO_DISPLAY = "Demo CEO"
DEMO_COMPANY = {
    "name": "NOVA TECH",
    "ceo_name": "Alex Rivera (Demo)",
    "industry": "AI & Technology",
    "description": "An AI copilot that helps small teams automate customer support.",
    "strategy": "Sustainable Growth",
}


def ensure_demo() -> int:
    """Create the demo user and NOVA TECH if they do not exist. Returns the demo user id."""
    user = repo.get_user_by_username(DEMO_USERNAME)
    if user is None:
        # The demo account is never logged into with a password; a random hash blocks password login.
        uid = repo.create_user(DEMO_USERNAME, DEMO_DISPLAY, auth_service.hash_password(secrets.token_urlsafe(24)),
                               is_demo=True)
    else:
        uid = int(user["id"])
    if repo.get_company_for_user(uid) is None:
        repo.create_company(uid, state=initial_state(), **DEMO_COMPANY)
    return uid


def reset_demo() -> int:
    user = repo.get_user_by_username(DEMO_USERNAME)
    if user is not None:
        repo.delete_company_for_user(int(user["id"]))
    return ensure_demo()
