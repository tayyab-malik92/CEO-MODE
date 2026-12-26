"""Investor board member: challenges assumptions. Also evaluates pitches."""
from __future__ import annotations

import json
import logging

from pydantic import ValidationError

from agents.base_agent import ExecutiveAgent, cost_share, fmt_rw, m, runway_after
from agents.schemas import AgentAnalysis, BoardContext, PitchDimension, PitchEvaluation
from services import ai_service

log = logging.getLogger(__name__)


class InvestorAgent(ExecutiveAgent):
    key = "investor"
    name = "Victoria Hale"
    title = "Investor, Board Member"
    icon = "briefcase"
    color = "#F16C78"
    personality = "Direct, demanding, experienced and difficult to impress."
    criteria = [
        "Evidence behind the CEO's assumptions",
        "Unit economics: acquisition cost, lifetime value, payback",
        "Strategic coherence with the stated company strategy",
        "Downside scenario and survival odds",
        "Whether the move builds a defensible business",
    ]
    system_prompt = (
        "You are Victoria Hale, an experienced investor on the board of a fictional startup in a business simulation. "
        "You evaluate strategic decisions, challenge assumptions, assess growth potential, identify financial and "
        "market risks and ask difficult questions. You are direct, demanding and hard to impress. You rarely SUPPORT; "
        "when you are not convinced, use CAUTION and challenge the CEO with a pointed key_question."
    )

    def demo_analysis(self, ctx: BoardContext) -> AgentAnalysis:
        a, p = ctx.action, ctx.projection
        share = cost_share(ctx)
        cat = a.get("category")
        new = p.get("new_customers", 0)
        rw = runway_after(ctx)
        reasoning_given = len(ctx.ceo_reasoning.strip()) >= 40

        if cat in ("marketing", "partnership"):
            spend = a.get("immediate_cost", 0)
            cac = spend / new if new else 0
            ltv = ctx.arpc / max(0.01, ctx.churn_rate)
            return AgentAnalysis(
                position="CAUTION" if share < 0.45 else "OPPOSE", confidence_score=74,
                reasoning=(f"You are buying roughly {new} customers at about {m(cac)} each. With {m(ctx.arpc)}/month per "
                           f"customer and {ctx.churn_rate:.1%} churn, a customer is worth about {m(ltv)}. "
                           + ("Your reasoning doesn't yet show why this is the best use of capital."
                              if not reasoning_given else "Your reasoning is noted, but I want the unit economics.")),
                main_risk="Buying growth at a loss is not a business model.",
                recommendation="Show me acquisition cost, payback period and a downside case before scaling spend.",
                key_question="What evidence supports the expected customer acquisition cost and return on this investment?")
        if cat == "pricing" and a.get("price_change_pct", 0) < 0:
            return AgentAnalysis(
                position="OPPOSE", confidence_score=80,
                reasoning=("Matching a larger competitor on price is a race to the bottom you can't win with "
                           f"{m(ctx.cash)} in the bank. It tells me you don't believe in your differentiation."),
                main_risk="You become the cheaper copy of the market leader.",
                recommendation="Compete on a segment the competitor underserves.",
                key_question="Why would a customer choose you if you are no longer cheaper and not clearly better?")
        if cat == "cost":
            return AgentAnalysis(
                position="SUPPORT" if (rw is None or rw > 6) else "CAUTION", confidence_score=63,
                reasoning=(f"Discipline is welcome; runway becomes {fmt_rw(rw)}. But a company can't cut its way to "
                           f"a category-leading position."),
                main_risk="Survival without a growth plan is slow failure.",
                recommendation="Pair the savings with one focused growth bet.",
                key_question="What will you do with the extra months of runway?")
        if cat == "product":
            return AgentAnalysis(
                position="CAUTION", confidence_score=66,
                reasoning=(f"Product investment is defensible if it targets retention. Churn is {ctx.churn_rate:.1%}. "
                           f"I'll back it if you can name the metric it moves."),
                main_risk="Building features nobody asked for.",
                recommendation="Tie the investment to a retention target you report next month.",
                key_question="Which customer complaint does this investment eliminate?")
        if a.get("financing", 0):
            return AgentAnalysis(
                position="CAUTION", confidence_score=64,
                reasoning="Debt extends runway but adds a fixed obligation. Investors will look closely at it in the next round.",
                main_risk="A repayment schedule that collides with a slow quarter.",
                recommendation="Use the time to fix what caused the rejection.",
                key_question="What changes in your metrics before you pitch again?")
        return AgentAnalysis(
            position="CAUTION", confidence_score=60,
            reasoning=("I don't see the strategic thesis yet. " + ("" if reasoning_given else
                       "You've given me very little reasoning to evaluate.")).strip(),
            main_risk="Reactive decisions without a coherent strategy.",
            recommendation="Articulate how this fits the strategy you chose at founding.",
            key_question=f"How does this decision serve your {ctx.strategy} strategy?")

    # ------------------------------------------------------------- pitch evaluation
    PITCH_SYSTEM = (
        "You are Victoria Hale, a demanding investor in a fictional startup simulation. Evaluate the pitch on five "
        "dimensions (0-100 each). Be specific and tough. All figures are fictional. Respond with JSON only:\n"
        '{"problem_clarity":{"score":int,"comment":str},"market_opportunity":{"score":int,"comment":str},'
        '"business_model":{"score":int,"comment":str},"financial_sustainability":{"score":int,"comment":str},'
        '"execution_strategy":{"score":int,"comment":str},"strengths":[str],"weaknesses":[str],'
        '"questions":[str],"improvements":[str]}  (2-4 items per list)'
    )

    def evaluate_pitch(self, pitch: dict, company: dict) -> tuple[PitchEvaluation, str, str | None]:
        """Returns (evaluation, source, error). Score and verdict are computed in Python from dimension scores."""
        if ai_service.live_enabled():
            try:
                raw = ai_service.chat_json(self.PITCH_SYSTEM,
                                           json.dumps({"pitch": pitch, "simulated_company_metrics": company}),
                                           temperature=0.5, max_tokens=900)
                return PitchEvaluation.model_validate(raw), "LIVE", None
            except (ai_service.AIUnavailable, ValidationError) as exc:
                log.warning("Pitch live evaluation failed: %s", exc)
                return demo_pitch(pitch, company), "FALLBACK", str(exc)[:160]
        return demo_pitch(pitch, company), "DEMO", None


def _depth(text: str) -> float:
    """0..1 rough measure of specificity: length plus presence of numbers."""
    t = (text or "").strip()
    words = len(t.split())
    has_num = any(ch.isdigit() for ch in t)
    return min(1.0, words / 40) * 0.75 + (0.25 if has_num else 0.0)


def demo_pitch(pitch: dict, company: dict) -> PitchEvaluation:
    """Deterministic rubric: specificity of each answer plus real simulated company metrics."""
    d = {k: _depth(pitch.get(k, "")) for k in
         ["problem", "solution", "target_market", "business_model", "traction", "funding", "growth_strategy"]}
    runway = company.get("runway")
    runway_s = 1.0 if runway is None else min(1.0, runway / 8)
    margin = company.get("revenue", 0) / max(1.0, company.get("expenses", 1))

    def sc(x: float) -> int:
        return int(round(max(10, min(95, 25 + x * 70))))

    pc = sc(0.7 * d["problem"] + 0.3 * d["solution"])
    mo = sc(d["target_market"])
    bm = sc(0.7 * d["business_model"] + 0.3 * min(1, margin))
    fs = sc(0.35 * d["funding"] + 0.35 * runway_s + 0.3 * min(1, margin))
    ex = sc(0.6 * d["growth_strategy"] + 0.4 * d["traction"])
    dims = {"problem": pc, "market": mo, "model": bm, "finance": fs, "execution": ex}

    def comment(score: int, good: str, bad: str) -> str:
        return good if score >= 65 else bad

    strengths, weaknesses = [], []
    labels = {"problem": "Problem definition", "market": "Market sizing", "model": "Business model",
              "finance": "Financial position", "execution": "Execution plan"}
    for k, v in sorted(dims.items(), key=lambda kv: -kv[1])[:2]:
        strengths.append(f"{labels[k]} is one of the stronger parts of the pitch ({v}/100).")
    for k, v in sorted(dims.items(), key=lambda kv: kv[1])[:2]:
        weaknesses.append(f"{labels[k]} needs work ({v}/100): be more specific and quantify it.")
    if margin < 1:
        weaknesses.append(f"Revenue covers only {margin:.0%} of monthly expenses in the simulation.")
    questions = [
        "What does it cost you to acquire one customer, and how long until they pay it back?",
        f"With {company.get('customers', 0)} customers today, what milestone does this funding buy?",
        "Why will you win against a competitor that just cut prices by 35%?",
    ]
    if not any(ch.isdigit() for ch in pitch.get("target_market", "")):
        questions.append("How large is your reachable market in numbers, not adjectives?")
    improvements = [
        "Lead with one number that proves demand.",
        "Show unit economics: acquisition cost, lifetime value and payback.",
        "Tie the funding ask to specific milestones and a timeline.",
    ]
    return PitchEvaluation(
        problem_clarity=PitchDimension(score=pc, comment=comment(pc, "The pain point is clear and specific.",
                                                                 "The problem is described too generally.")),
        market_opportunity=PitchDimension(score=mo, comment=comment(mo, "Target market is defined with some scale.",
                                                                    "I can't tell how big or reachable this market is.")),
        business_model=PitchDimension(score=bm, comment=comment(bm, "Revenue logic is understandable.",
                                                                "How you make money is unclear or unproven.")),
        financial_sustainability=PitchDimension(score=fs, comment=comment(
            fs, "Runway and the funding ask are reasonably aligned.",
            "The financial position and the funding ask don't yet add up.")),
        execution_strategy=PitchDimension(score=ex, comment=comment(ex, "There is a credible plan with traction behind it.",
                                                                    "Execution plan lacks concrete steps and evidence.")),
        strengths=strengths, weaknesses=weaknesses[:4], questions=questions[:4], improvements=improvements)


def pitch_score_and_verdict(ev: PitchEvaluation) -> tuple[int, str]:
    weights = {"Problem clarity": 0.2, "Market opportunity": 0.2, "Business model": 0.2,
               "Financial sustainability": 0.2, "Execution strategy": 0.2}
    score = int(round(sum(ev.dimension_scores()[k] * w for k, w in weights.items())))
    verdict = "PROMISING" if score >= 70 else ("NEEDS REVISION" if score >= 50 else "NOT CONVINCING YET")
    return score, verdict
