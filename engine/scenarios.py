"""Business scenarios, crises and the approved action catalogue.

Python maps every CEO choice (including custom proposals) onto ActionParams here.
"""
from __future__ import annotations

from typing import Callable, Optional

from pydantic import BaseModel

from engine import assumptions as A
from engine.simulation import ActionParams, CompanyState, MarketConditions


# ---------------------------------------------------------------------------------
# Action builders (the only way decisions become simulation parameters)
# ---------------------------------------------------------------------------------

def marketing(amount: float, mitigation: float = 0.4) -> ActionParams:
    amount = float(max(1_000, min(30_000, amount)))
    return ActionParams(
        key="marketing", label=f"Invest ${amount:,.0f} in marketing", category="marketing",
        immediate_cost=amount, marketing_spend=amount, recurring_expense_delta=400,
        pressure_mitigation=mitigation, morale_delta=2,
        notes=[f"Spend above ${A.MARKETING_EFFICIENT_SPEND:,.0f} has diminishing returns.",
               "Adds $400/month in campaign management tooling."])


def price_cut(pct: float, mitigation: Optional[float] = None) -> ActionParams:
    pct = float(max(0.05, min(0.40, pct)))
    return ActionParams(
        key="price_cut", label=f"Cut prices by {pct:.0%}", category="pricing",
        price_change_pct=-pct, pressure_mitigation=mitigation if mitigation is not None else min(0.9, 0.35 + pct * 1.5),
        morale_delta=-1,
        notes=["Lowers revenue per customer for every customer, not just new ones.",
               "Attracts price-sensitive switchers once."])


def product(amount: float = A.PRODUCT_INVESTMENT_DEFAULT, mitigation: float = 0.35) -> ActionParams:
    amount = float(max(3_000, min(25_000, amount)))
    scale = amount / A.PRODUCT_INVESTMENT_DEFAULT
    return ActionParams(
        key="product", label=f"Invest ${amount:,.0f} in product improvements", category="product",
        immediate_cost=amount, quality_delta=round(4 * scale, 1), morale_delta=3,
        delayed_churn_delta=-round(A.PRODUCT_CHURN_REDUCTION * scale, 4),
        delayed_quality_delta=round((A.PRODUCT_QUALITY_GAIN - 4) * scale, 1),
        pressure_mitigation=mitigation,
        notes=["Most retention benefit lands one month later."])


def cost_cut(amount: float = A.COST_CUT_DEFAULT, base_expenses: float = A.STARTING_EXPENSES,
             mitigation: float = 0.2) -> ActionParams:
    amount = float(max(500, min(base_expenses * A.COST_CUT_MAX_SHARE, amount)))
    k = amount / 1000
    return ActionParams(
        key="cost_cut", label=f"Cut ${amount:,.0f}/month of operating expenses", category="cost",
        recurring_expense_delta=-amount, morale_delta=-round(A.COST_CUT_MORALE_PER_1000 * k, 1),
        quality_delta=-round(A.COST_CUT_QUALITY_PER_1000 * k, 1), pressure_mitigation=mitigation,
        notes=[f"Capped at {A.COST_CUT_MAX_SHARE:.0%} of monthly expenses."])


def hire(n: int = 1, mitigation: float = 0.3) -> ActionParams:
    n = int(max(1, min(3, n)))
    return ActionParams(
        key="hire", label=f"Hire {n} employee{'s' if n > 1 else ''}", category="hiring",
        immediate_cost=A.HIRING_FEE * n, hires=n, morale_delta=4, pressure_mitigation=mitigation,
        notes=[f"Each hire adds ${A.COST_PER_EMPLOYEE:,.0f}/month and {A.CUSTOMERS_PER_EMPLOYEE} customers of capacity."])


def partnership(amount: float, mitigation: float = 0.3) -> ActionParams:
    amount = float(max(1_000, min(15_000, amount)))
    return ActionParams(
        key="partnership", label=f"Launch a ${amount:,.0f} channel partnership", category="partnership",
        immediate_cost=amount, growth_bonus=round(0.01 + amount / 1_000_000, 4), recurring_expense_delta=250,
        pressure_mitigation=mitigation,
        notes=["Partnerships raise organic growth rather than buying customers directly."])


CUSTOM_CATEGORIES = {
    "marketing": "Marketing / customer acquisition",
    "pricing": "Pricing change",
    "product": "Product / engineering investment",
    "cost": "Cost reduction",
    "hiring": "Hiring",
    "partnership": "Partnership / distribution",
}


def map_custom(category: str, budget: float, description: str, state: CompanyState) -> ActionParams:
    """Python, not the LLM, maps a structured custom proposal onto approved parameters."""
    if category == "marketing":
        a = marketing(budget)
    elif category == "pricing":
        pct = max(0.05, min(0.4, budget / 100 if budget > 1 else budget))
        a = price_cut(pct)
    elif category == "product":
        a = product(budget)
    elif category == "cost":
        a = cost_cut(budget, state.expenses)
    elif category == "hiring":
        a = hire(max(1, int(round(budget))) if budget < 10 else 1)
    elif category == "partnership":
        a = partnership(budget)
    else:
        raise ValueError(f"Unknown custom action category: {category}")
    a.key = f"custom_{a.key}"
    a.label = f"Custom: {description[:80]}" if description else a.label
    a.notes.insert(0, f"Mapped by the simulation engine to approved '{CUSTOM_CATEGORIES[category]}' parameters.")
    return a


# ---------------------------------------------------------------------------------
# Scenarios (Decision Center)
# ---------------------------------------------------------------------------------

class Option(BaseModel):
    key: str
    letter: str
    title: str
    summary: str
    configurable: Optional[str] = None  # "amount" | "pct" | "count"
    default: float = 0
    min_value: float = 0
    max_value: float = 0
    step: float = 0


class Scenario(BaseModel):
    key: str
    title: str
    kicker: str
    situation: str
    market: MarketConditions
    options: list[Option]
    severity: str = "HIGH"


STANDARD_OPTIONS = [
    Option(key="price_cut", letter="A", title="Reduce prices to compete",
           summary="Cut price per customer to match the market. Wins switchers, shrinks margin.",
           configurable="pct", default=0.25, min_value=0.05, max_value=0.40, step=0.05),
    Option(key="marketing", letter="B", title="Invest in marketing",
           summary="Buy customer acquisition with cash. Fast, expensive, diminishing returns.",
           configurable="amount", default=10_000, min_value=2_000, max_value=30_000, step=1_000),
    Option(key="product", letter="C", title="Improve the product instead",
           summary="Fund engineering to raise quality and retention. Benefit is partly delayed.",
           configurable="amount", default=12_000, min_value=3_000, max_value=25_000, step=1_000),
    Option(key="cost_cut", letter="D", title="Preserve cash and reduce expenses",
           summary="Lower the monthly burn. Extends runway, costs morale and some quality.",
           configurable="amount", default=2_000, min_value=500, max_value=3_200, step=100),
    Option(key="custom", letter="E", title="Propose a custom strategic action",
           summary="Describe your own move. The board advises; the engine maps it to approved parameters."),
]

SCENARIOS: list[Scenario] = [
    Scenario(
        key="competitor_attack", title="The Competitor Attack", kicker="MARKET THREAT",
        situation=("A major competitor has reduced product prices by 35%. Your customer growth is declining. "
                   "Your company must decide how to respond."),
        market=MarketConditions(extra_churn=0.06, organic_growth=0.0, cac_multiplier=1.3),
        options=STANDARD_OPTIONS),
    Scenario(
        key="scaling_pressure", title="Growing Pains", kicker="OPERATIONS",
        situation=("Support tickets are piling up and response times have doubled. Customers are noticing. "
                   "The team says it cannot keep this pace."),
        market=MarketConditions(extra_churn=0.025, organic_growth=0.03, morale_shock=-4),
        options=[
            Option(key="hire", letter="A", title="Hire to expand capacity",
                   summary="Add people. Raises payroll, relieves overload, lifts morale.",
                   configurable="count", default=1, min_value=1, max_value=3, step=1),
            *STANDARD_OPTIONS[1:3],
            STANDARD_OPTIONS[3],
            STANDARD_OPTIONS[4],
        ], severity="MEDIUM"),
    Scenario(
        key="steady_market", title="Open Market Month", kicker="STRATEGY",
        situation=("The market is calm this month. There is no fire to fight, which makes this the moment "
                   "to choose where the company goes next."),
        market=MarketConditions(extra_churn=0.0, organic_growth=0.035),
        options=[
            STANDARD_OPTIONS[1], STANDARD_OPTIONS[2],
            Option(key="hire", letter="C", title="Hire ahead of growth",
                   summary="Add capacity before you need it.", configurable="count",
                   default=1, min_value=1, max_value=3, step=1),
            STANDARD_OPTIONS[3], STANDARD_OPTIONS[4],
        ], severity="LOW"),
]


def scenario_for(index: int) -> Scenario:
    return SCENARIOS[index] if index < len(SCENARIOS) else SCENARIOS[-1]


def build_action(option_key: str, value: float, state: CompanyState, scenario: Scenario) -> ActionParams:
    if option_key == "marketing":
        mitig = 0.4 if scenario.key == "competitor_attack" else 0.3
        return marketing(value, mitig)
    if option_key == "price_cut":
        return price_cut(value)
    if option_key == "product":
        mitig = 0.35 if scenario.key == "competitor_attack" else 0.5
        return product(value, mitig)
    if option_key == "cost_cut":
        return cost_cut(value, state.expenses)
    if option_key == "hire":
        mitig = 0.8 if scenario.key == "scaling_pressure" else 0.2
        return hire(int(value), mitig)
    raise ValueError(f"Unknown option {option_key}")


# ---------------------------------------------------------------------------------
# Crises (Crisis Room)
# ---------------------------------------------------------------------------------

class CrisisResponse(BaseModel):
    key: str
    title: str
    summary: str
    lead_agent: str  # which executive champions this response


class Crisis(BaseModel):
    key: str
    title: str
    description: str
    severity: str
    business_impact: list[str]
    market: MarketConditions
    responses: list[CrisisResponse]


def _crisis_actions() -> dict[str, dict[str, Callable[[CompanyState], ActionParams]]]:
    return {
        "cto_resignation": {
            "hire_replacement": lambda s: ActionParams(
                key="hire_replacement", label="Hire a replacement CTO", category="hiring",
                immediate_cost=4_000, hires=1, recurring_expense_delta=600, morale_delta=3,
                pressure_mitigation=0.8, notes=["Senior hire: recruiting fee plus a salary premium."]),
            "redistribute": lambda s: ActionParams(
                key="redistribute", label="Redistribute responsibilities", category="operations",
                morale_delta=-6, quality_delta=-2, pressure_mitigation=0.45,
                notes=["No cost, but the remaining team absorbs the load."]),
            "delay_development": lambda s: ActionParams(
                key="delay_development", label="Delay product development", category="cost",
                growth_bonus=-0.01, pressure_mitigation=0.25,
                notes=["Saves effort now; the roadmap slips and growth slows."]),
            "contractor": lambda s: ActionParams(
                key="contractor", label="Bring in a contractor", category="product",
                immediate_cost=3_000, recurring_expense_delta=2_200, pressure_mitigation=0.7,
                notes=["Fast coverage at a premium monthly rate."]),
        },
        "funding_rejection": {
            "reduce_spending": lambda s: cost_cut(1_500, s.expenses, 0.6).model_copy(
                update={"key": "reduce_spending", "label": "Reduce spending"}),
            "improve_traction": lambda s: ActionParams(
                key="improve_traction", label="Improve traction before fundraising", category="marketing",
                immediate_cost=4_000, marketing_spend=4_000, growth_bonus=0.01, pressure_mitigation=0.5,
                notes=["Small, measurable acquisition push to build a better story."]),
            "alternative_funding": lambda s: ActionParams(
                key="alternative_funding", label="Seek alternative funding (bridge loan)", category="financing",
                financing=15_000, financing_label="Bridge loan (fictional, repaid at $900/month)",
                recurring_expense_delta=900, morale_delta=2, pressure_mitigation=0.7,
                notes=["Cash arrives as debt: it creates a recurring repayment obligation."]),
            "immediate_revenue": lambda s: ActionParams(
                key="immediate_revenue", label="Focus on immediate revenue (raise prices 10%)", category="pricing",
                price_change_pct=0.10, churn_delta=0.01, pressure_mitigation=0.5,
                notes=["Higher price lifts revenue per customer but some customers leave."]),
        },
        "product_outage": {
            "pause_and_fix": lambda s: ActionParams(
                key="pause_and_fix", label="Pause growth initiatives and fix the issue", category="product",
                immediate_cost=3_000, quality_delta=10, growth_bonus=-0.02, pressure_mitigation=0.75,
                notes=["Growth stalls for a month while the root cause is fixed."]),
            "external_support": lambda s: ActionParams(
                key="external_support", label="Hire external technical support", category="product",
                immediate_cost=6_000, quality_delta=8, pressure_mitigation=0.85,
                notes=["Expensive, fastest recovery."]),
            "transparent_comms": lambda s: ActionParams(
                key="transparent_comms", label="Communicate transparently with customers", category="operations",
                immediate_cost=500, morale_delta=2, pressure_mitigation=0.5, delayed_churn_delta=-0.003,
                notes=["Trust recovers partly; the underlying bug still needs work."]),
            "quick_patch": lambda s: ActionParams(
                key="quick_patch", label="Attempt a quick patch", category="product",
                pressure_mitigation=0.3, delayed_quality_delta=-5,
                notes=["Cheap now; creates technical debt that lowers quality next month."]),
        },
    }


CRISES: list[Crisis] = [
    Crisis(
        key="cto_resignation", title="CTO Resignation", severity="CRITICAL",
        description="Your technical co-founder has resigned. Product development is at risk.",
        business_impact=["Headcount -1 (their salary leaves payroll)", "Product quality shock -12",
                         "Team morale shock -10", "Extra churn +2% from slower fixes"],
        market=MarketConditions(employee_change=-1, expense_change=-A.COST_PER_EMPLOYEE, quality_shock=-12,
                                morale_shock=-10, extra_churn=0.02, organic_growth=0.02),
        responses=[
            CrisisResponse(key="hire_replacement", title="Hire a replacement",
                           summary="$4,000 recruiting, senior salary. Restores capability fastest.", lead_agent="coo"),
            CrisisResponse(key="redistribute", title="Redistribute responsibilities",
                           summary="Free, but the team carries the weight.", lead_agent="cfo"),
            CrisisResponse(key="delay_development", title="Delay product development",
                           summary="Protect cash, accept a slower roadmap.", lead_agent="investor"),
            CrisisResponse(key="contractor", title="Bring in a contractor",
                           summary="$3,000 onboarding + $2,200/month. Flexible coverage.", lead_agent="cto"),
        ]),
    Crisis(
        key="funding_rejection", title="Funding Rejection", severity="HIGH",
        description="An investor has rejected your proposal. Your runway is becoming a concern.",
        business_impact=["Team morale shock -6", "No new capital arriving", "Growth slows to 2%"],
        market=MarketConditions(morale_shock=-6, organic_growth=0.02, extra_churn=0.005),
        responses=[
            CrisisResponse(key="reduce_spending", title="Reduce spending",
                           summary="Cut $1,500/month. Longer runway, lower morale.", lead_agent="cfo"),
            CrisisResponse(key="improve_traction", title="Improve traction before fundraising",
                           summary="$4,000 targeted push to prove demand.", lead_agent="cmo"),
            CrisisResponse(key="alternative_funding", title="Seek alternative funding",
                           summary="$15,000 bridge loan, repaid at $900/month.", lead_agent="investor"),
            CrisisResponse(key="immediate_revenue", title="Focus on immediate revenue",
                           summary="Raise prices 10%. More revenue per customer, more churn.", lead_agent="cmo"),
        ]),
    Crisis(
        key="product_outage", title="Product Outage", severity="CRITICAL",
        description="A serious product issue has affected customer trust.",
        business_impact=["Up to 8% of customers leave immediately", "Extra churn +4%",
                         "Product quality shock -15", "Team morale shock -5"],
        market=MarketConditions(trust_loss=0.08, extra_churn=0.04, quality_shock=-15, morale_shock=-5,
                                organic_growth=0.01),
        responses=[
            CrisisResponse(key="pause_and_fix", title="Pause growth and fix the issue",
                           summary="$3,000. Root-cause fix, growth stalls.", lead_agent="cto"),
            CrisisResponse(key="external_support", title="Hire external technical support",
                           summary="$6,000. Fastest, most expensive recovery.", lead_agent="coo"),
            CrisisResponse(key="transparent_comms", title="Communicate transparently",
                           summary="$500. Preserves trust, bug remains.", lead_agent="cmo"),
            CrisisResponse(key="quick_patch", title="Attempt a quick patch",
                           summary="Free now, technical debt later.", lead_agent="cfo"),
        ]),
]

CRISIS_BY_KEY = {c.key: c for c in CRISES}


def build_crisis_action(crisis_key: str, response_key: str, state: CompanyState) -> ActionParams:
    try:
        return _crisis_actions()[crisis_key][response_key](state)
    except KeyError as exc:
        raise ValueError(f"Unknown crisis response {crisis_key}/{response_key}") from exc
