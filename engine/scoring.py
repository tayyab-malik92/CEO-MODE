"""Transparent CEO performance scoring from recorded decisions. No randomness."""
from __future__ import annotations

from typing import Optional

from engine import assumptions as A
from engine.simulation import CompanyState

TRAITS = ["Financial judgment", "Strategic thinking", "Risk management", "Leadership",
          "Operational execution", "Growth orientation"]


def _c(v: float) -> float:
    return round(max(0.0, min(100.0, v)), 1)


def _runway(state: CompanyState) -> float:
    return 24.0 if state.runway is None else min(24.0, state.runway)


def decision_value(d: dict) -> float:
    """How much a decision improved the company: health delta plus a runway term."""
    b, a = CompanyState(**d["before"]), CompanyState(**d["after"])
    return round((a.health - b.health) + 2 * (_runway(a) - _runway(b)) + (a.customers - b.customers) * 0.1, 2)


def compute_scores(decisions: list[dict], start: CompanyState, end: CompanyState) -> dict:
    """Return trait scores (0-100) and the formula notes that produced them."""
    notes: dict[str, str] = {}
    if not decisions:
        return {"scores": {t: 50.0 for t in TRAITS}, "notes": {t: "No decisions recorded yet." for t in TRAITS}}

    n = len(decisions)
    spend_shares = [d["params"].get("immediate_cost", 0) / max(1.0, d["before"]["cash"]) for d in decisions]
    avg_share = sum(spend_shares) / n
    big_bets = sum(1 for s in spend_shares if s >= 0.3)
    growth_moves = sum(1 for d in decisions if d["params"].get("category") in ("marketing", "pricing", "partnership"))
    product_moves = sum(1 for d in decisions if d["params"].get("category") == "product")
    cost_moves = sum(1 for d in decisions if d["params"].get("category") in ("cost", "financing"))
    categories = {d["params"].get("category") for d in decisions}
    overloads = sum(1 for d in decisions if any("overloaded" in w for w in d["explanation"].get("warnings", [])))
    price_cut_total = sum(-d["params"].get("price_change_pct", 0) for d in decisions
                          if d["params"].get("price_change_pct", 0) < 0)
    against_board = 0
    for d in decisions:
        board = d.get("board") or {}
        if board.get("oppose", 0) >= 3:
            against_board += 1
    cust_growth = (end.customers - start.customers) / max(1, start.customers)
    runway_end = _runway(end)
    health_delta = end.health - start.health

    fin = 70 - avg_share * 120 + (runway_end - 6) * 3 - price_cut_total * 40 - (40 if end.status == "INSOLVENT" else 0)
    notes["Financial judgment"] = (f"Avg {avg_share:.0%} of cash spent per decision, ending runway "
                                   f"{end.runway_label}, cumulative price cuts {price_cut_total:.0%}.")
    strat = 50 + health_delta * 1.5 + (len(categories) - 1) * 6 - against_board * 6
    notes["Strategic thinking"] = (f"Health moved {health_delta:+.0f} pts, {len(categories)} distinct levers used, "
                                   f"{against_board} decision(s) taken against a 3+ opposing board.")
    risk = 100 - end.risk - big_bets * 8 + cost_moves * 3
    notes["Risk management"] = f"Ending risk score {end.risk:.0f}/100, {big_bets} bet(s) above 30% of cash."
    lead = end.morale + (end.morale - start.morale) * 0.5
    notes["Leadership"] = f"Team morale moved from {start.morale:.0f} to {end.morale:.0f}."
    ops = 0.6 * end.quality + 40 - overloads * 12
    notes["Operational execution"] = f"Product quality {end.quality:.0f}/100, {overloads} month(s) with an overloaded team."
    growth = 40 + cust_growth * 120 + growth_moves / n * 30
    notes["Growth orientation"] = (f"Customers {start.customers} -> {end.customers} ({cust_growth:+.0%}), "
                                   f"{growth_moves}/{n} decisions were growth moves.")
    _ = product_moves
    scores = {"Financial judgment": _c(fin), "Strategic thinking": _c(strat), "Risk management": _c(risk),
              "Leadership": _c(lead), "Operational execution": _c(ops), "Growth orientation": _c(growth)}
    return {"scores": scores, "notes": notes}


PERSONALITIES = {
    "The Visionary": "You invest in the product and the long game, betting that quality compounds.",
    "The Financial Strategist": "You treat cash as oxygen. Every dollar has to earn its place.",
    "The Risk Taker": "You make bold bets with a large share of your cash, accepting exposure for upside.",
    "The Growth Hacker": "You chase customers and market share, and you use pricing and marketing as weapons.",
    "The Operational Leader": "You protect the team and execution quality before chasing headlines.",
    "The Balanced CEO": "You spread decisions across levers and avoid extremes.",
}


def personality(decisions: list[dict], scores: dict[str, float]) -> tuple[str, str]:
    """Rule-based classification from measurable behaviour. Returns (type, reason)."""
    if not decisions:
        return "The Balanced CEO", "Make decisions to reveal your leadership style."
    n = len(decisions)
    shares = [d["params"].get("immediate_cost", 0) / max(1.0, d["before"]["cash"]) for d in decisions]
    cats = [d["params"].get("category") for d in decisions]
    growth = sum(c in ("marketing", "pricing", "partnership") for c in cats) / n
    product = sum(c == "product" for c in cats) / n
    frugal = sum(c in ("cost", "financing") for c in cats) / n
    ops = sum(c in ("hiring", "operations") for c in cats) / n
    if max(shares) >= 0.35 and scores["Risk management"] < 55:
        return "The Risk Taker", f"Your largest single bet used {max(shares):.0%} of available cash."
    if product >= 0.5:
        return "The Visionary", f"{product:.0%} of your decisions invested in the product."
    if growth >= 0.5:
        return "The Growth Hacker", f"{growth:.0%} of your decisions targeted customer growth."
    if frugal >= 0.5 or (scores["Financial judgment"] >= 75 and sum(shares) / n < 0.1):
        return "The Financial Strategist", "You consistently protected cash and runway."
    if ops >= 0.4 or scores["Operational execution"] >= 80:
        return "The Operational Leader", "You prioritised team capacity and execution."
    spread = max(scores.values()) - min(scores.values())
    return "The Balanced CEO", f"Your trait scores are within {spread:.0f} points of each other."


def reality_check(decisions: list[dict], start: CompanyState, end: CompanyState,
                  scores: dict[str, float]) -> list[str]:
    """Observations generated from the actual decision log."""
    if not decisions:
        return ["You have not made a decision yet. A CEO title without decisions is just a title."]
    obs: list[str] = []
    n = len(decisions)
    cats = [d["params"].get("category") for d in decisions]
    growth = sum(c in ("marketing", "pricing", "partnership") for c in cats)
    spent = sum(d["params"].get("immediate_cost", 0) for d in decisions)
    cash_delta = end.cash - start.cash
    if growth >= max(1, n / 2) and end.net_burn > 0 and (end.runway or 99) < 6:
        obs.append(f"You repeatedly prioritized growth ({growth} of {n} decisions) but runway fell to "
                   f"{end.runway_label}. Ambition is visible; cash discipline is not yet.")
    elif growth >= max(1, n / 2):
        obs.append(f"You leaned on growth levers in {growth} of {n} decisions and kept the company alive while doing it.")
    if spent > start.cash * 0.4:
        obs.append(f"You committed ${spent:,.0f} in one-off spending, {spent / start.cash:.0%} of starting capital.")
    cuts = [d for d in decisions if d["params"].get("price_change_pct", 0) < 0]
    if cuts:
        obs.append(f"You cut prices {len(cuts)} time(s). Revenue per customer is now ${end.arpc:,.2f} vs "
                   f"${A.LIST_PRICE:,.2f} list. Price cuts apply to every customer, not just new ones.")
    if end.morale < start.morale - 8:
        obs.append(f"Team morale fell from {start.morale:.0f} to {end.morale:.0f}. Your people felt the decisions before your customers did.")
    elif end.morale > start.morale + 5:
        obs.append(f"Morale rose from {start.morale:.0f} to {end.morale:.0f}. The team trusts your direction.")
    overruled = [d for d in decisions if (d.get("board") or {}).get("oppose", 0) >= 3]
    if overruled:
        obs.append(f"You overruled a majority-opposed board {len(overruled)} time(s). That takes conviction; "
                   "check whether the outcomes justified it.")
    if end.customers > start.customers:
        obs.append(f"You grew from {start.customers} to {end.customers} customers.")
    else:
        obs.append(f"Customers went from {start.customers} to {end.customers}. Retention needs attention.")
    obs.append(f"Cash moved {cash_delta:+,.0f} over {n} decision(s). Ending status: {end.status}.")
    return obs


def best_and_worst(decisions: list[dict]) -> tuple[Optional[dict], Optional[dict]]:
    if not decisions:
        return None, None
    ranked = sorted(decisions, key=decision_value)
    return ranked[-1], (ranked[0] if len(ranked) > 1 else None)
