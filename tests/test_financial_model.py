from engine import financial_model as fm
from engine.simulation import initial_state


def test_revenue_formula():
    assert fm.revenue(120, 25) == 3000
    assert fm.revenue(-5, 25) == 0


def test_net_burn():
    assert fm.net_burn(8000, 3000) == 5000
    assert fm.net_burn(3000, 8000) == -5000


def test_runway_is_safe():
    assert fm.runway_months(50_000, 8_000) == 6.25
    assert fm.runway_months(50_000, 0) is None          # no division by zero
    assert fm.runway_months(50_000, -100) is None       # cash-flow positive
    assert fm.runway_months(0, 8_000) == 0.0
    assert fm.runway_months(-10, 8_000) == 0.0
    assert fm.format_runway(None) == "Cash-flow positive"


def test_initial_runway_is_calculated_not_hardcoded():
    s = initial_state()
    assert s.revenue == 0 and s.net_burn == 8000
    assert s.runway == 6.25 and s.status == "STABLE"
