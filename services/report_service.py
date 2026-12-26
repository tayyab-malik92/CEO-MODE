"""CEO performance report built from recorded decisions and stored states."""
from __future__ import annotations

from database import repository as repo
from engine import scoring
from engine.simulation import CompanyState


def build_report(company_id: int) -> dict:
    decisions = repo.decisions(company_id)
    start = repo.first_state(company_id)
    end = repo.latest_state(company_id)
    sc = scoring.compute_scores(decisions, start, end)
    ptype, preason = scoring.personality(decisions, sc["scores"])
    best, worst = scoring.best_and_worst(decisions)

    mistakes: list[str] = []
    strengths: list[str] = []
    lessons: list[str] = []
    improve: list[str] = []
    for d in decisions:
        b, a = CompanyState(**d["before"]), CompanyState(**d["after"])
        share = d["params"].get("immediate_cost", 0) / max(1.0, b.cash)
        if share >= 0.3:
            mistakes.append(f"Month {d['month']}: '{d['title']}' used {share:.0%} of available cash in one move.")
        if d["params"].get("price_change_pct", 0) < 0:
            mistakes.append(f"Month {d['month']}: price cut lowered revenue per customer to ${a.arpc:,.2f}.")
        if any("overloaded" in w for w in d["explanation"].get("warnings", [])):
            mistakes.append(f"Month {d['month']}: growth outpaced team capacity, hurting morale.")
        if a.health - b.health >= 5:
            strengths.append(f"Month {d['month']}: '{d['title']}' lifted company health by {a.health - b.health:.0f} points.")
        if (a.runway is None) or (b.runway is not None and a.runway is not None and a.runway > b.runway + 1):
            strengths.append(f"Month {d['month']}: '{d['title']}' extended runway to {a.runway_label}.")

    scores = sc["scores"]
    if scores["Financial judgment"] < 55:
        lessons.append("Cash is time. Every dollar spent shortens the window to find a sustainable model.")
        improve.append("Stage large investments and release the next tranche only when metrics confirm the return.")
    if scores["Leadership"] < 60:
        lessons.append("Morale moves before metrics do. Teams feel cuts and overload first.")
        improve.append("Pair difficult decisions with a clear explanation to the team and protect key people.")
    if scores["Operational execution"] < 60:
        lessons.append("Growth the team can't serve turns into churn.")
        improve.append("Match acquisition pushes with capacity: hiring, onboarding and product reliability.")
    if scores["Growth orientation"] < 45:
        lessons.append("Survival without growth is slow decline. Investors fund momentum.")
        improve.append("Keep at least one measurable growth bet running, even in lean months.")
    if scores["Risk management"] < 50:
        improve.append("Run the downside case before approving: what happens if the bet returns half of the plan?")
    if not lessons:
        lessons.append("Balanced decisions compound. Keep testing each move against cash, team and customers.")
    if not improve:
        improve.append("Push for sharper unit economics: know your acquisition cost and payback before scaling.")

    return {
        "decisions": decisions, "start": start, "end": end, "scores": scores, "notes": sc["notes"],
        "personality": ptype, "personality_reason": preason,
        "personality_desc": scoring.PERSONALITIES[ptype],
        "reality": scoring.reality_check(decisions, start, end, scores),
        "best": best, "worst": worst, "mistakes": mistakes[:5], "strengths": strengths[:5],
        "lessons": lessons[:4], "improve": improve[:4],
        "overall": round(sum(scores.values()) / len(scores), 1),
    }
