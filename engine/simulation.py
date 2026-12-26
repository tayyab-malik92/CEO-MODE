"""Central deterministic simulation engine.

The LLM never touches this module's outputs. Every consequence is computed here from
explicit parameters (engine/assumptions.py) and explained line by line.
"""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field, field_validator

from engine import assumptions as A
from engine import financial_model as fm


class SimulationError(ValueError):
    """Raised when a decision would create an invalid company state."""


class PendingEffect(BaseModel):
    month: int
    label: str
    churn_delta: float = 0.0
    quality_delta: float = 0.0
    morale_delta: float = 0.0


class CompanyState(BaseModel):
    month: int = A.STARTING_MONTH
    cash: float = A.STARTING_CASH
    revenue: float = 0.0
    expenses: float = A.STARTING_EXPENSES
    customers: int = A.STARTING_CUSTOMERS
    employees: int = A.STARTING_EMPLOYEES
    morale: float = A.STARTING_MORALE
    quality: float = A.STARTING_QUALITY
    arpc: float = A.LIST_PRICE
    churn_rate: float = A.BASE_CHURN
    health: float = A.STARTING_HEALTH
    risk: float = 35.0
    growth: float = 50.0
    status: str = "STABLE"
    scenario_index: int = 0
    pending: list[PendingEffect] = Field(default_factory=list)

    @property
    def net_burn(self) -> float:
        return fm.net_burn(self.expenses, self.revenue)

    @property
    def runway(self) -> Optional[float]:
        return fm.runway_months(self.cash, self.net_burn)

    @property
    def runway_label(self) -> str:
        return fm.format_runway(self.runway)

    @property
    def capacity(self) -> int:
        return self.employees * A.CUSTOMERS_PER_EMPLOYEE

    @property
    def load(self) -> float:
        return self.customers / max(1, self.capacity)


class MarketConditions(BaseModel):
    """Pressure applied by the current scenario or crisis. Actions mitigate it (0..1)."""
    extra_churn: float = 0.0
    organic_growth: float = A.BASE_ORGANIC_GROWTH
    cac_multiplier: float = 1.0
    quality_shock: float = 0.0
    morale_shock: float = 0.0
    trust_loss: float = 0.0          # share of customers lost immediately if unmitigated
    employee_change: int = 0         # e.g. a resignation
    expense_change: float = 0.0      # recurring change caused by the event itself


class ActionParams(BaseModel):
    """Approved simulation parameters. Custom proposals are mapped onto this structure by Python."""
    key: str
    label: str
    category: str
    immediate_cost: float = Field(0.0, ge=0)
    marketing_spend: float = Field(0.0, ge=0)
    price_change_pct: float = Field(0.0, ge=-0.5, le=0.5)
    recurring_expense_delta: float = 0.0
    hires: int = Field(0, ge=-3, le=5)
    morale_delta: float = 0.0
    quality_delta: float = 0.0
    churn_delta: float = 0.0
    delayed_churn_delta: float = 0.0
    delayed_quality_delta: float = 0.0
    pressure_mitigation: float = Field(0.0, ge=0, le=1)
    growth_bonus: float = 0.0
    financing: float = Field(0.0, ge=0)          # explicit, labelled external money (e.g. bridge loan)
    financing_label: str = ""
    notes: list[str] = Field(default_factory=list)

    @field_validator("marketing_spend")
    @classmethod
    def _spend_le_cost(cls, v, info):
        cost = info.data.get("immediate_cost", 0.0)
        if v > cost + 1e-6:
            raise ValueError("marketing_spend cannot exceed immediate_cost")
        return v


class Outcome(BaseModel):
    before: CompanyState
    after: CompanyState
    cash_after_decision: float
    explanation: list[str]
    warnings: list[str]
    new_customers: int
    lost_customers: int


def _clamp(v: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, v))


def marketing_customers(spend: float, cac_multiplier: float) -> int:
    """Diminishing returns above the efficient-spend threshold."""
    if spend <= 0:
        return 0
    efficient = min(spend, A.MARKETING_EFFICIENT_SPEND)
    excess = max(0.0, spend - A.MARKETING_EFFICIENT_SPEND) * A.MARKETING_DIMINISHING_FACTOR
    cac = A.BASE_CAC * max(0.1, cac_multiplier)
    return int((efficient + excess) / cac)


def score_health(state: CompanyState, customer_growth: float) -> tuple[float, float, float]:
    """Returns (health, risk, growth) scores on 0-100."""
    runway_s = fm.runway_score(state.runway, A.RUNWAY_TARGET_MONTHS)
    growth_s = _clamp(50 + customer_growth * 100)
    w = A.HEALTH_WEIGHTS
    health = (w["runway"] * runway_s + w["morale"] * state.morale
              + w["quality"] * state.quality + w["growth"] * growth_s)
    overload = max(0.0, state.load - 1.0) * 100
    risk = _clamp(100 - 0.65 * runway_s - 0.2 * state.morale + overload * 0.5 + (10 if state.cash <= 0 else 0))
    return round(_clamp(health), 1), round(risk, 1), round(growth_s, 1)


def status_for(state: CompanyState) -> str:
    if state.cash <= 0:
        return "INSOLVENT"
    if state.net_burn <= 0:
        return "PROFITABLE"
    r = state.runway or 0
    if r < 3:
        return "CRITICAL"
    if r < 6:
        return "AT RISK"
    return "STABLE"


def initial_state() -> CompanyState:
    s = CompanyState()
    s.health, s.risk, s.growth = score_health(s, 0.0)
    s.health = A.STARTING_HEALTH  # spec-defined starting health
    s.status = status_for(s)
    return s


def apply_action(state: CompanyState, action: ActionParams, market: MarketConditions) -> Outcome:
    """Apply a CEO decision and simulate the following month. Pure and deterministic."""
    if state.status == "INSOLVENT":
        raise SimulationError("The company is insolvent. Reset the simulation to continue.")
    if action.immediate_cost > state.cash + 1e-6:
        raise SimulationError(
            f"This action costs {fm.money(action.immediate_cost)} but only {fm.money(state.cash)} is available."
        )
    if state.employees + action.hires + market.employee_change < 1:
        raise SimulationError("The company needs at least one employee.")

    before = state.model_copy(deep=True)
    s = state.model_copy(deep=True)
    why: list[str] = []
    warn: list[str] = []
    pressure = 1.0 - action.pressure_mitigation

    # 1. Immediate decision cost and explicit financing
    s.cash -= action.immediate_cost
    if action.immediate_cost:
        why.append(f"Immediate cost of {fm.money(action.immediate_cost)} paid from cash "
                   f"({action.immediate_cost / before.cash:.0%} of available cash).")
    if action.financing:
        s.cash += action.financing
        why.append(f"{action.financing_label or 'External financing'}: +{fm.money(action.financing)} cash "
                   f"(this is borrowed or granted money, not earned revenue).")
    cash_after_decision = round(s.cash, 2)

    # 2. Delayed effects from earlier decisions that land this month
    due = [p for p in s.pending if p.month <= s.month + 1]
    s.pending = [p for p in s.pending if p.month > s.month + 1]
    for p in due:
        s.churn_rate += p.churn_delta
        s.quality += p.quality_delta
        s.morale += p.morale_delta
        why.append(f"Delayed effect arrived: {p.label}.")

    # 3. Structural changes from the action and the event
    if action.price_change_pct:
        old = s.arpc
        s.arpc = round(s.arpc * (1 + action.price_change_pct), 2)
        why.append(f"Average revenue per customer moved from {fm.money(old)} to {fm.money(s.arpc)} "
                   f"({action.price_change_pct:+.0%}).")
    if action.hires:
        s.employees += action.hires
        s.expenses += action.hires * A.COST_PER_EMPLOYEE
        why.append(f"Team changed by {action.hires:+d} ({fm.money(abs(action.hires) * A.COST_PER_EMPLOYEE)}/month "
                   f"{'added to' if action.hires > 0 else 'removed from'} payroll).")
    if action.recurring_expense_delta:
        s.expenses += action.recurring_expense_delta
        why.append(f"Recurring monthly expenses changed by {action.recurring_expense_delta:+,.0f}.")
    if market.employee_change:
        s.employees += market.employee_change
        why.append(f"Event changed headcount by {market.employee_change:+d}.")
    if market.expense_change:
        s.expenses += market.expense_change
        why.append(f"Event changed recurring expenses by {market.expense_change:+,.0f}.")
    s.expenses = max(0.0, round(s.expenses, 2))

    s.morale += action.morale_delta + market.morale_shock * pressure
    s.quality += action.quality_delta + market.quality_shock * pressure
    s.churn_rate += action.churn_delta
    if action.morale_delta:
        why.append(f"Team morale impact of the decision: {action.morale_delta:+.0f}.")
    if action.quality_delta:
        why.append(f"Product quality impact of the decision: {action.quality_delta:+.0f}.")
    if market.morale_shock or market.quality_shock:
        why.append(f"The event hit morale by {market.morale_shock * pressure:+.0f} and product quality by "
                   f"{market.quality_shock * pressure:+.0f} after your response absorbed "
                   f"{action.pressure_mitigation:.0%} of the pressure.")
    if action.delayed_churn_delta or action.delayed_quality_delta:
        s.pending.append(PendingEffect(
            month=s.month + 2, label=f"{action.label} (benefit realised one month later)",
            churn_delta=action.delayed_churn_delta, quality_delta=action.delayed_quality_delta))
        why.append("Part of the benefit is delayed: it will apply at the end of next month.")
    s.churn_rate = _clamp(s.churn_rate, A.MIN_CHURN, A.MAX_CHURN)
    s.morale = _clamp(s.morale)
    s.quality = _clamp(s.quality)

    # 4. Simulate the month: churn, organic growth, acquisition
    start_customers = s.customers
    effective_churn = s.churn_rate + market.extra_churn * pressure
    if s.quality < 70:
        effective_churn += (70 - s.quality) / 100 * 0.05
    if s.morale < 50:
        effective_churn += 0.01
    overload = max(0.0, (start_customers / max(1, s.capacity)) - 1.0)
    if overload > 0:
        effective_churn += overload * 10 * A.OVERLOAD_CHURN_PER_10PCT
    effective_churn = _clamp(effective_churn, A.MIN_CHURN, A.MAX_CHURN)

    trust_lost = int(round(start_customers * market.trust_loss * pressure))
    churned = int(round((start_customers - trust_lost) * effective_churn))
    organic = int(round(start_customers * max(0.0, market.organic_growth + action.growth_bonus)))
    acquired = marketing_customers(action.marketing_spend, market.cac_multiplier)
    switchers = 0
    if action.price_change_pct < 0:
        switchers = int(round(start_customers * -action.price_change_pct * A.PRICE_ELASTICITY))

    s.customers = max(0, start_customers - trust_lost - churned + organic + acquired + switchers)
    why.append(f"Customers: {start_customers} start, -{churned} churned ({effective_churn:.1%} effective churn"
               f"{', includes competitor/event pressure' if market.extra_churn * pressure > 0 else ''})"
               + (f", -{trust_lost} lost trust" if trust_lost else "")
               + (f", +{organic} organic" if organic else "")
               + (f", +{acquired} from {fm.money(action.marketing_spend)} marketing" if acquired else "")
               + (f", +{switchers} price-sensitive switchers" if switchers else "")
               + f" = {s.customers}.")
    if market.cac_multiplier > 1 and acquired:
        why.append(f"Acquisition cost was {market.cac_multiplier:.1f}x normal because the market is contested "
                   f"(effective CAC {fm.money(A.BASE_CAC * market.cac_multiplier)}).")

    # Team load after growth
    new_load = s.customers / max(1, s.capacity)
    if new_load > 1:
        hit = (new_load - 1) * 10 * A.OVERLOAD_MORALE_PER_10PCT
        s.morale = _clamp(s.morale - hit)
        warn.append(f"Team overloaded: {s.customers} customers vs capacity {s.capacity} "
                    f"({s.employees} employees x {A.CUSTOMERS_PER_EMPLOYEE}). Morale -{hit:.0f}.")

    # 5. Financials for the month
    s.revenue = fm.revenue(s.customers, s.arpc)
    if before.revenue == 0 and s.revenue > 0:
        why.append(f"Pilot customers converted to paid plans at {fm.money(s.arpc)}/month.")
    s.cash = round(s.cash - s.expenses + s.revenue, 2)
    why.append(f"Month operations: -{fm.money(s.expenses)} expenses +{fm.money(s.revenue)} revenue "
               f"= net {fm.money(s.revenue - s.expenses)}. Cash now {fm.money(s.cash)}.")

    # 6. Scores and status
    growth_rate = (s.customers - start_customers) / max(1, start_customers)
    s.health, s.risk, s.growth = score_health(s, growth_rate)
    s.month += 1
    s.status = status_for(s)

    if s.status == "INSOLVENT":
        warn.append("Cash is exhausted. The company is insolvent in this simulation.")
    elif s.status == "CRITICAL":
        warn.append(f"Runway is critical: {s.runway_label}.")
    if s.arpc < A.LIST_PRICE * 0.7:
        warn.append("Price is more than 30% below list price. Margins are thin.")
    if s.morale < 55:
        warn.append(f"Morale is low ({s.morale:.0f}/100). Expect attrition risk.")

    return Outcome(before=before, after=s, cash_after_decision=cash_after_decision, explanation=why,
                   warnings=warn, new_customers=organic + acquired + switchers, lost_customers=churned + trust_lost)
