import pytest

from agents import orchestrator
from agents.base_agent import ExecutiveAgent
from agents.cfo import CFOAgent
from agents.schemas import AgentAnalysis
from engine import scenarios as sc
from engine.simulation import initial_state
from services import ai_service

COMPANY = {"name": "NOVA TECH", "industry": "AI & Technology", "strategy": "Sustainable Growth"}


def ctx_for(action):
    scen = sc.SCENARIOS[0]
    return orchestrator.build_context(COMPANY, initial_state(), scen.title, scen.situation, action.label,
                                      "Counter the competitor", action, scen.market)


def test_demo_board_works_without_groq_and_disagrees():
    res = orchestrator.run_board(ctx_for(sc.marketing(20_000)))
    pos = {r.agent_key: r.position for r in res.responses}
    assert len(res.responses) == 5
    assert all(r.source == "DEMO" for r in res.responses)
    assert pos["cfo"] == "OPPOSE" and pos["cmo"] == "SUPPORT"
    assert pos["cto"] == "CAUTION" and pos["coo"] == "CAUTION" and pos["investor"] in ("CAUTION", "OPPOSE")
    assert res.summary.mode == "DEMO SIMULATION"
    assert res.summary.support == 1 and res.summary.oppose >= 1
    assert "evidence" in res.summary.key_question.lower()


def test_responses_depend_on_the_proposal():
    a = {r.agent_key: r.position for r in orchestrator.run_board(ctx_for(sc.marketing(20_000))).responses}
    b = {r.agent_key: r.position for r in orchestrator.run_board(ctx_for(sc.cost_cut(2_000))).responses}
    assert a != b
    assert b["cfo"] == "SUPPORT" and b["cmo"] == "OPPOSE"


class BrokenAgent(ExecutiveAgent):
    key = "cfo"
    name = "Broken"
    title = "Chief Financial Officer"
    icon = "landmark"
    color = "#fff"
    personality = "x"
    criteria = ["x"]
    system_prompt = "x"

    def analyze(self, ctx):
        raise RuntimeError("boom")

    def demo_analysis(self, ctx):
        return CFOAgent().demo_analysis(ctx)


def test_one_agent_failure_does_not_break_the_board():
    agents = [BrokenAgent()] + orchestrator.AGENTS[1:]
    res = orchestrator.run_board(ctx_for(sc.marketing(20_000)), agents)
    assert len(res.responses) == 5
    broken = res.responses[0]
    assert broken.source == "FALLBACK" and broken.error == "RuntimeError"
    assert all(r.source == "DEMO" for r in res.responses[1:])


def test_malformed_llm_output_falls_back(monkeypatch):
    monkeypatch.setattr(ai_service, "live_enabled", lambda: True)
    monkeypatch.setattr(ai_service, "chat_json", lambda *a, **k: {"position": "MAYBE", "confidence_score": "lots"})
    r = CFOAgent().analyze(ctx_for(sc.marketing(20_000)))
    assert r.source == "FALLBACK" and r.error == "Malformed AI response"


def test_api_failure_falls_back(monkeypatch):
    def fail(*a, **k):
        raise ai_service.AIUnavailable("Could not reach Groq")
    monkeypatch.setattr(ai_service, "live_enabled", lambda: True)
    monkeypatch.setattr(ai_service, "chat_json", fail)
    res = orchestrator.run_board(ctx_for(sc.marketing(20_000)))
    assert all(r.source == "FALLBACK" for r in res.responses)
    assert res.summary.mode.startswith("MIXED")


def test_valid_live_output_is_labelled_live(monkeypatch):
    monkeypatch.setattr(ai_service, "live_enabled", lambda: True)
    monkeypatch.setattr(ai_service, "chat_json", lambda *a, **k: {
        "position": "challenge", "reasoning": "We need evidence before we spend this.", "main_risk": "Burn",
        "recommendation": "Stage it", "confidence_score": 0.8, "key_question": "Why now?"})
    r = CFOAgent().analyze(ctx_for(sc.marketing(20_000)))
    assert r.source == "LIVE" and r.position == "CAUTION" and r.confidence_score == 80


def test_schema_rejects_out_of_range_confidence():
    with pytest.raises(Exception):
        AgentAnalysis(position="SUPPORT", reasoning="long enough reasoning", main_risk="risk",
                      recommendation="do it", confidence_score=150)


def test_custom_classification_demo():
    c = orchestrator.classify_custom("Partner with two accounting platforms as a reseller channel")
    assert c.category == "partnership" and c.source == "DEMO"
