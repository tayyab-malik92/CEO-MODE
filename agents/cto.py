"""CTO: product roadmap, quality, technical capacity."""
from __future__ import annotations

from agents.base_agent import ExecutiveAgent, m
from agents.schemas import AgentAnalysis, BoardContext


class CTOAgent(ExecutiveAgent):
    key = "cto"
    name = "Dev Patel"
    title = "Chief Technology Officer"
    icon = "cpu"
    color = "#22D3A6"
    personality = "Practical, technically ambitious, protective of long-term product quality."
    criteria = [
        "Product quality and its effect on churn",
        "Engineering capacity to support the decision",
        "Technical debt created or paid down",
        "Infrastructure readiness for more users",
        "Whether the decision strengthens the product moat",
    ]
    system_prompt = (
        "You are Dev Patel, CTO of a fictional early-stage startup in a business simulation. You own the product "
        "roadmap, technical feasibility, product quality, engineering resources, technical debt and infrastructure. "
        "You are practical and ambitious, and you believe a better product beats a cheaper one."
    )

    def demo_analysis(self, ctx: BoardContext) -> AgentAnalysis:
        a, p = ctx.action, ctx.projection
        cat = a.get("category")
        q_after = p.get("quality_after", ctx.quality)
        growth = p.get("customers_after", ctx.customers) - ctx.customers

        if cat == "product":
            return AgentAnalysis(
                position="SUPPORT", confidence_score=82,
                reasoning=(f"Quality is {ctx.quality:.0f}/100 today and churn is {ctx.churn_rate:.1%}. Investing in the "
                           f"product is the only response the competitor can't copy by changing a price tag. The "
                           f"engine shows quality reaching {q_after:.0f} this month with more retention gains next month."),
                main_risk="The benefit is delayed; we absorb competitive pressure for a month before it pays off.",
                recommendation="Fund it and ship the retention features customers ask about most first.",
                key_question="Which two features would make a customer refuse to switch for a 35% discount?")
        if a.get("delayed_quality_delta", 0) < 0:
            return AgentAnalysis(
                position="OPPOSE", confidence_score=80,
                reasoning="A quick patch hides the symptom. The engine already shows quality falling again next month "
                          "because the root cause remains.",
                main_risk="Repeat incidents and compounding technical debt.",
                recommendation="Spend the time on a root-cause fix, even if growth pauses.",
                key_question="What happens to trust if this fails a second time?")
        if growth > 25 or cat == "marketing":
            return AgentAnalysis(
                position="CAUTION", confidence_score=70,
                reasoning=(f"This could add about {max(growth, 0)} customers in a month. Before we drive more traffic, "
                           f"the product experience has to hold. Quality is {ctx.quality:.0f}/100, and new users judge "
                           f"us on their first week."),
                main_risk="More traffic exposes weak spots in onboarding and reliability.",
                recommendation="Reserve part of the budget for onboarding and reliability before scaling the campaign.",
                key_question="Is the product ready for the customers we are about to buy?")
        if cat == "cost":
            return AgentAnalysis(
                position="CAUTION", confidence_score=66,
                reasoning=(f"Cutting {m(abs(a.get('recurring_expense_delta', 0)))}/month usually comes out of tooling and "
                           f"engineering time. Quality is projected at {q_after:.0f}/100 afterwards."),
                main_risk="Quality erosion shows up as churn one or two months later.",
                recommendation="Protect the core engineering budget; cut elsewhere first.",
                key_question="Which part of the product are we willing to let degrade?")
        if cat == "pricing":
            return AgentAnalysis(
                position="CAUTION", confidence_score=60,
                reasoning="Pricing changes don't fix the product gap. If customers leave for a cheaper option, it means "
                          "our value isn't clear enough.",
                main_risk="We train customers to judge us on price rather than capability.",
                recommendation="Pair any price move with a visible product improvement.",
                key_question="What do we offer that the competitor can't?")
        return AgentAnalysis(
            position="SUPPORT" if cat in ("hiring", "operations") else "CAUTION", confidence_score=64,
            reasoning=(f"From an engineering perspective this is manageable. Projected quality is {q_after:.0f}/100 "
                       f"and the team can absorb it."),
            main_risk="Context switching slows the roadmap.",
            recommendation="Proceed, and keep a protected block of engineering time.",
            key_question="What roadmap item moves out to make room for this?")
