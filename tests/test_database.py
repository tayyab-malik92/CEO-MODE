import uuid

import pytest

from database import connection
from database import repository as repo
from database.repository import DuplicateDecision
from database.seed import ensure_demo, reset_demo
from engine import scenarios as sc
from engine.simulation import initial_state
from services import auth_service
from services import game_service as gs


def _play(cid, action=None):
    s = repo.latest_state(cid)
    scen = sc.scenario_for(s.scenario_index)
    return gs.execute_decision(cid, "scenario", scen.key, action or sc.marketing(10_000), scen.market, "test",
                               uuid.uuid4().hex)


def test_company_data_persists_after_restart():
    uid = ensure_demo()
    cid = repo.get_company_for_user(uid)["id"]
    _play(cid)
    cash = repo.latest_state(cid).cash
    # Simulate an application restart: forget in-process init and read through a brand-new connection.
    connection._initialized.clear()
    import sqlite3
    import config
    raw = sqlite3.connect(config.db_path())
    assert raw.execute("SELECT cash FROM simulation_states WHERE company_id=? ORDER BY id DESC LIMIT 1",
                       (cid,)).fetchone()[0] == cash
    raw.close()
    assert repo.latest_state(cid).cash == cash
    assert len(repo.decisions(cid)) == 1
    assert ensure_demo() == uid  # seeding again does not recreate the company
    assert repo.get_company_for_user(uid)["id"] == cid


def test_duplicate_decision_is_rejected():
    uid = ensure_demo()
    cid = repo.get_company_for_user(uid)["id"]
    s = repo.latest_state(cid)
    scen = sc.SCENARIOS[0]
    key = uuid.uuid4().hex
    gs.execute_decision(cid, "scenario", scen.key, sc.marketing(10_000), scen.market, "", key)
    with pytest.raises(DuplicateDecision):
        gs.execute_decision(cid, "scenario", scen.key, sc.marketing(10_000), scen.market, "", key)
    assert len(repo.decisions(cid)) == 1
    assert repo.latest_state(cid).month == s.month + 1


def test_company_creation_is_idempotent():
    uid = repo.create_user("alice", "Alice", auth_service.hash_password("password123"))
    a = repo.create_company(uid, "A", "Alice", "FinTech", "desc here", "Product First", initial_state())
    b = repo.create_company(uid, "B", "Alice", "FinTech", "desc here", "Product First", initial_state())
    assert a == b and repo.get_company_for_user(uid)["name"] == "A"


def test_user_isolation():
    u1 = repo.create_user("u_one", "One", auth_service.hash_password("password123"))
    u2 = repo.create_user("u_two", "Two", auth_service.hash_password("password123"))
    c1 = repo.create_company(u1, "One Co", "One", "EdTech", "desc here", "Product First", initial_state())
    c2 = repo.create_company(u2, "Two Co", "Two", "EdTech", "desc here", "Product First", initial_state())
    _play(c1)
    assert len(repo.decisions(c1)) == 1 and repo.decisions(c2) == []
    assert repo.latest_state(c2).month == 1


def test_auth_hashes_and_validates():
    uid = auth_service.signup("bob_ceo", "Bob", "supersecret", "supersecret")
    row = repo.get_user(uid)
    assert row["password_hash"] != "supersecret" and row["password_hash"].startswith("$2")
    assert auth_service.login("bob_ceo", "supersecret") == uid
    with pytest.raises(auth_service.AuthError):
        auth_service.login("bob_ceo", "wrong")
    with pytest.raises(auth_service.AuthError):
        auth_service.signup("bob_ceo", "Bob", "supersecret", "supersecret")
    with pytest.raises(auth_service.AuthError):
        auth_service.signup("x", "Bob", "short", "short")


def test_demo_account_cannot_password_login_and_resets():
    uid = ensure_demo()
    with pytest.raises(auth_service.AuthError):
        auth_service.login("demo_ceo", "")
    cid = repo.get_company_for_user(uid)["id"]
    _play(cid)
    reset_demo()
    new = repo.get_company_for_user(uid)
    assert repo.decisions(new["id"]) == [] and repo.latest_state(new["id"]).cash == 50_000


def test_achievements_unlock_once():
    uid = ensure_demo()
    cid = repo.get_company_for_user(uid)["id"]
    out = _play(cid)
    assert "survive_month" in out["unlocked"] and "first_investment" in out["unlocked"]
    assert repo.sync_achievements(cid) == []
    assert repo.total_xp(cid) == 200
