"""CMO: acquisition, positioning, pricing, retention."""
from __future__ import annotations

from agents.base_agent import ExecutiveAgent, m
from agents.schemas import AgentAnalysis, BoardContext


class CMOAgent(ExecutiveAgent):
    key = "cmo"
    name = "Sofia Alvarez"
    title = "Chief Marketing Officer"
    icon = "megaphone"
    color = "#8B5CF6"
    personality = "Creative, persuasive, competitive and growth-oriented."
    criteria = [
        "Customer acquisition volume and cost",
        "Market positioning versus competitors",
        "Pricing perception",
        "Retention and word of mouth",
        "Speed of response to market moves",
    ]
    system_prompt = (
        "You are Sofia Alvarez, CMO of a fictional early-stage startup in a business simulation. You own customer "
        "acquisition, positioning, campaigns, pricing and retention. You are creative, competitive and growth-oriented, "
        "and you push the company to act before it loses momentum."
    )

    def demo_analysis(self, ctx: BoardContext) -> AgentAnalysis:
        a, p = ctx.action, ctx.projection
        cat = a.get("category")
        new = p.get("new_customers", 0)
        lost = p.get("lost_customers", 0)
        after = p.get("customers_after", ctx.customers)

        if cat in ("marketing", "partnership"):
            spend = a.get("marketing_spend", a.get("immediate_cost", 0))
            cac = spend / new if new else 0
            return AgentAnalysis(
                position="SUPPORT", confidence_score=min(90, 70 + int(new / 5)),
                reasoning=(f"Customer acquisition is weakening and we lose about {lost} customers a month under this "
                           f"pressure. A targeted campaign brings in roughly {new} new customers"
                           + (f" at about {m(cac)} each" if cac else "")
                           + f", taking us to {after}. Standing still is how a competitor wins."),
                main_risk="Acquisition cost is higher in a contested market and may rise further.",
                recommendation="Approve, target our best-fit segment first, and measure acquisition cost weekly.",
                key_question="Are we willing to let the competitor set the narrative this month?")
        if cat == "pricing" and a.get("price_change_pct", 0) < 0:
            return AgentAnalysis(
                position="SUPPORT", confidence_score=66,
                reasoning=(f"A price response directly neutralises the competitor's main message. The engine expects "
                           f"about {new} new or returning customers. Customers notice a price move faster than a feature."),
                main_risk="A price war we cannot afford if the competitor cuts again.",
                recommendation="Frame it as a launch offer so we keep room to restore pricing.",
                key_question="What is our response if they cut another 10%?")
        if cat == "pricing":
            return AgentAnalysis(
                position="CAUTION", confidence_score=58,
                reasoning="Raising prices while trust is fragile can push customers to ask whether we're worth it.",
                main_risk="Higher churn among price-sensitive customers.",
                recommendation="Grandfather existing customers for a month and explain the added value.",
                key_question="How will we justify the new price to our most loyal customers?")
        if cat == "product":
            return AgentAnalysis(
                position="CAUTION", confidence_score=62,
                reasoning=(f"A better product helps retention, but it gives us nothing to say in market this month. "
                           f"We are projected to lose {lost} customers while we build."),
                main_risk="Losing share during the build period.",
                recommendation="Ship a visible quick win and pair the roadmap with a retention campaign.",
                key_question="What can we announce to customers in the next two weeks?")
        if cat == "cost":
            return AgentAnalysis(
                position="OPPOSE", confidence_score=72,
                reasoning=(f"Cutting costs while a competitor attacks is retreating. We'd end at about {after} "
                           f"customers. Growth stalls, and stalled startups struggle to raise."),
                main_risk="Momentum loss that is expensive to rebuild.",
                recommendation="Keep a minimum acquisition budget even if we trim elsewhere.",
                key_question="How do we grow if we stop investing in demand?")
        return AgentAnalysis(
            position="CAUTION", confidence_score=60,
            reasoning=f"This doesn't hurt the brand, but it doesn't win customers either. Projected base: {after}.",
            main_risk="The market reads silence as weakness.",
            recommendation="Pair the decision with a clear customer message.",
            key_question="What story do customers hear about us this month?")
