import pytest

from engine import assumptions as A
from engine import scenarios as sc
from engine.simulation import ActionParams, MarketConditions, SimulationError, apply_action, initial_state

MARKET = sc.SCENARIOS[0].market


def test_cash_decreases_by_investment_cost():
    s = initial_state()
    out = apply_action(s, sc.marketing(20_000), MARKET)
    assert out.cash_after_decision == s.cash - 20_000
    # month end = after decision - expenses + revenue
    assert out.after.cash == pytest.approx(out.cash_after_decision - out.after.expenses + out.after.revenue)


def test_revenue_follows_customers_and_arpc():
    out = apply_action(initial_state(), sc.marketing(10_000), MARKET)
    assert out.after.revenue == pytest.approx(out.after.customers * A.LIST_PRICE)


def test_price_cut_lowers_arpc_and_adds_switchers():
    base = apply_action(initial_state(), ActionParams(key="hold", label="hold", category="hold"), MARKET).after
    out = apply_action(initial_state(), sc.price_cut(0.25), MARKET).after
    assert out.arpc == pytest.approx(A.LIST_PRICE * 0.75)
    assert out.customers > base.customers
    assert out.revenue == pytest.approx(out.customers * out.arpc)


def test_cost_reduction_lowers_expenses_and_morale():
    s = initial_state()
    out = apply_action(s, sc.cost_cut(2_000), MARKET).after
    assert out.expenses == pytest.approx(s.expenses - 2_000)
    assert out.morale < s.morale


def test_cost_cut_is_capped():
    a = sc.cost_cut(50_000, base_expenses=8_000)
    assert a.recurring_expense_delta == -8_000 * A.COST_CUT_MAX_SHARE


def test_product_benefit_is_delayed():
    s = initial_state()
    out1 = apply_action(s, sc.product(12_000), MARKET)
    assert out1.after.pending and out1.after.churn_rate == s.churn_rate
    out2 = apply_action(out1.after, ActionParams(key="hold", label="hold", category="hold"), MARKET)
    assert not out2.after.pending and out2.after.churn_rate < s.churn_rate


def test_cannot_spend_more_than_cash():
    s = initial_state().model_copy(update={"cash": 5_000})
    with pytest.raises(SimulationError):
        apply_action(s, sc.marketing(10_000), MARKET)


def test_insolvency_is_explicit_and_blocks_further_play():
    s = initial_state().model_copy(update={"cash": 1_000})
    out = apply_action(s, ActionParams(key="hold", label="hold", category="hold"), MARKET)
    assert out.after.cash <= 0 and out.after.status == "INSOLVENT"
    assert any("insolvent" in w.lower() for w in out.warnings)
    with pytest.raises(SimulationError):
        apply_action(out.after, ActionParams(key="hold", label="hold", category="hold"), MARKET)


def test_financing_is_labelled_not_silent():
    s = initial_state()
    a = sc.build_crisis_action("funding_rejection", "alternative_funding", s)
    out = apply_action(s, a, sc.CRISIS_BY_KEY["funding_rejection"].market)
    assert out.cash_after_decision == s.cash + 15_000
    assert any("loan" in line.lower() for line in out.explanation)
    assert out.after.expenses == pytest.approx(s.expenses + 900)


def test_deterministic():
    a = apply_action(initial_state(), sc.marketing(15_000), MARKET)
    b = apply_action(initial_state(), sc.marketing(15_000), MARKET)
    assert a.after == b.after and a.explanation == b.explanation


def test_every_crisis_response_is_playable():
    for crisis in sc.CRISES:
        for r in crisis.responses:
            out = apply_action(initial_state(), sc.build_crisis_action(crisis.key, r.key, initial_state()), crisis.market)
            assert out.after.employees >= 1 and out.after.expenses >= 0 and out.explanation


def test_cto_resignation_reduces_headcount():
    c = sc.CRISIS_BY_KEY["cto_resignation"]
    out = apply_action(initial_state(), sc.build_crisis_action(c.key, "redistribute", initial_state()), c.market)
    assert out.after.employees == A.STARTING_EMPLOYEES - 1


def test_custom_action_maps_to_approved_params():
    a = sc.map_custom("marketing", 999_999, "Huge ad blitz", initial_state())
    assert a.immediate_cost == 30_000 and a.key == "custom_marketing"
    with pytest.raises(ValueError):
        sc.map_custom("teleport", 1, "x", initial_state())


def test_marketing_has_diminishing_returns():
    from engine.simulation import marketing_customers
    assert marketing_customers(20_000, 1) < 2 * marketing_customers(10_000, 1)
    assert marketing_customers(0, 1) == 0


def test_market_pressure_mitigation():
    hold = ActionParams(key="hold", label="hold", category="hold")
    full = hold.model_copy(update={"pressure_mitigation": 1.0})
    a = apply_action(initial_state(), hold, MarketConditions(extra_churn=0.1)).after
    b = apply_action(initial_state(), full, MarketConditions(extra_churn=0.1)).after
    assert b.customers > a.customers
