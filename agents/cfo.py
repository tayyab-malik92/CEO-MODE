"""CFO: cash flow, runway, profitability."""
from __future__ import annotations

from agents.base_agent import ExecutiveAgent, cost_share, fmt_rw, m, runway_after, runway_now
from agents.schemas import AgentAnalysis, BoardContext


class CFOAgent(ExecutiveAgent):
    key = "cfo"
    name = "Margaret Chen"
    title = "Chief Financial Officer"
    icon = "landmark"
    color = "#F4B860"
    personality = "Analytical, conservative, financially disciplined. Skeptical of unnecessary spending."
    criteria = [
        "Share of available cash consumed by the decision",
        "Runway before and after, using the engine projection",
        "Recurring expense commitments versus revenue",
        "Effect on revenue per customer and gross margin",
        "Whether returns are evidenced or assumed",
    ]
    system_prompt = (
        "You are Margaret Chen, CFO of a fictional early-stage startup in a business simulation. "
        "You own cash flow, budget allocation, profitability, runway and financial sustainability. "
        "You are analytical, conservative and skeptical of spending that is not backed by evidence. "
        "You quantify everything as a share of cash and months of runway."
    )

    def demo_analysis(self, ctx: BoardContext) -> AgentAnalysis:
        a, p = ctx.action, ctx.projection
        share = cost_share(ctx)
        cost = a.get("immediate_cost", 0)
        rw_b, rw_a = runway_now(ctx), runway_after(ctx)
        price = a.get("price_change_pct", 0)
        recurring = a.get("recurring_expense_delta", 0) + a.get("hires", 0) * 1600
        financing = a.get("financing", 0)

        if financing:
            return AgentAnalysis(
                position="CAUTION", confidence_score=68,
                reasoning=(f"{m(financing)} of bridge financing buys time, but it is debt, not revenue. It adds "
                           f"{m(recurring)}/month in repayments against revenue of {m(ctx.revenue)}."),
                main_risk="Debt service raises the monthly burn just as the company is under pressure.",
                recommendation="Take it only with a dated plan that makes the repayments affordable.",
                key_question="Which revenue line pays this loan back, and by when?")
        if price < 0:
            lost = abs(price) * ctx.customers * ctx.arpc
            return AgentAnalysis(
                position="OPPOSE", confidence_score=min(92, 65 + int(abs(price) * 100)),
                reasoning=(f"A {abs(price):.0%} price cut lowers revenue per customer from {m(ctx.arpc)} to "
                           f"{m(ctx.arpc * (1 + price))} on all {ctx.customers} customers, about {m(lost)}/month "
                           f"before any new customers arrive. We would be competing on the competitor's terms."),
                main_risk="Permanently lower margins that are very hard to reverse.",
                recommendation="Hold list price. If we must respond on price, use a time-limited offer for new customers only.",
                key_question="How many extra customers do we need each month just to stand still on revenue?")
        if share >= 0.25:
            return AgentAnalysis(
                position="OPPOSE", confidence_score=min(95, 60 + int(share * 80)),
                reasoning=(f"You're proposing {m(cost)}, which is {share:.0%} of our {m(ctx.cash)} cash. The engine "
                           f"projects runway of {fmt_rw(rw_a)} versus {fmt_rw(p.get('baseline_runway_after'))} if we "
                           f"hold, and month-end cash of {m(p.get('cash_after', 0))} versus "
                           f"{m(p.get('baseline_cash_after', 0))}. I need evidence the spend generates sustainable returns."),
                main_risk=f"One bet consumes {share:.0%} of capital with no proven acquisition cost.",
                recommendation=f"Stage it: commit {m(cost * 0.4)} now, release the rest only if acquisition cost holds.",
                key_question="What customer acquisition cost would make this investment pay back within 6 months?")
        base_rw = p.get("baseline_runway_after")
        if a.get("category") == "cost" or (rw_a is None and base_rw is not None) or (
                base_rw is not None and rw_a is not None and rw_a > base_rw + 0.5):
            return AgentAnalysis(
                position="SUPPORT", confidence_score=78,
                reasoning=(f"This protects the balance sheet. Projected runway is {fmt_rw(rw_a)} versus "
                           f"{fmt_rw(base_rw)} if we do nothing (today: {fmt_rw(rw_b)}), and monthly expenses settle "
                           f"at {m(p.get('expenses_after', ctx.expenses))}."),
                main_risk="Savings that quietly damage product quality or morale cost more later.",
                recommendation="Approve, and review the morale and quality numbers next month.",
                key_question="Which cut would you reverse first if revenue recovers?")
        return AgentAnalysis(
            position="CAUTION", confidence_score=62,
            reasoning=(f"{m(cost)} is {share:.0%} of cash and adds {m(max(0, recurring))}/month in recurring cost. "
                       f"Projected runway is {fmt_rw(rw_a)}. Affordable, but not free."),
            main_risk="Small commitments accumulate into a burn rate we can't sustain.",
            recommendation="Proceed with a clear spending cap and a success metric for next month.",
            key_question="What metric tells us next month that this was worth it?")
