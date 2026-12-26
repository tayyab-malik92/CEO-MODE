"""Pure financial formulas. No I/O, no randomness."""
from __future__ import annotations

from typing import Optional


def revenue(customers: int, arpc: float) -> float:
    """Revenue = Customers x Average Revenue Per Customer."""
    return round(max(0, customers) * max(0.0, arpc), 2)


def net_burn(expenses: float, monthly_revenue: float) -> float:
    """Monthly Net Burn = Monthly Expenses - Revenue (negative means profitable)."""
    return round(expenses - monthly_revenue, 2)


def runway_months(cash: float, burn: float) -> Optional[float]:
    """Runway = Cash / positive net burn.

    Returns None when the company is cash-flow positive (burn <= 0), and 0.0 when cash is exhausted.
    Never divides by zero.
    """
    if cash <= 0:
        return 0.0
    if burn <= 0:
        return None
    return round(cash / burn, 2)


def format_runway(runway: Optional[float]) -> str:
    if runway is None:
        return "Cash-flow positive"
    if runway <= 0:
        return "0 months"
    if runway >= 99:
        return "99+ months"
    return f"{runway:.1f} months"


def runway_score(runway: Optional[float], target: float) -> float:
    if runway is None:
        return 100.0
    return max(0.0, min(100.0, runway / target * 100))


def lifetime_value(arpc: float, churn: float) -> float:
    if churn <= 0:
        return arpc * 60  # cap at five years
    return round(arpc / churn, 2)


def payback_months(cac: float, arpc: float) -> Optional[float]:
    if arpc <= 0:
        return None
    return round(cac / arpc, 1)


def money(value: float) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.0f}"
