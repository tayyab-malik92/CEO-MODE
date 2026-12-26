"""COO: execution capacity, hiring, morale."""
from __future__ import annotations

from agents.base_agent import ExecutiveAgent, m
from agents.schemas import AgentAnalysis, BoardContext


class COOAgent(ExecutiveAgent):
    key = "coo"
    name = "Marcus Okafor"
    title = "Chief Operating Officer"
    icon = "users"
    color = "#5EA8FF"
    personality = "Organized, execution-focused, operationally realistic."
    criteria = [
        "Team capacity versus customer load",
        "Employee morale and burnout risk",
        "Execution complexity and sequencing",
        "Hiring needs and resource allocation",
        "Operational risks during the change",
    ]
    system_prompt = (
        "You are Marcus Okafor, COO of a fictional early-stage startup in a business simulation. You own hiring, team "
        "productivity, execution, operations, employee morale and resource allocation. You are organized and "
        "realistic: you care whether the plan can actually be executed by the people we have."
    )

    def demo_analysis(self, ctx: BoardContext) -> AgentAnalysis:
        a, p = ctx.action, ctx.projection
        cat = a.get("category")
        cap = p.get("capacity_after", ctx.team_capacity)
        after = p.get("customers_after", ctx.customers)
        morale_after = p.get("morale_after", ctx.morale)
        load = after / max(1, cap)

        if a.get("hires", 0) > 0:
            return AgentAnalysis(
                position="SUPPORT", confidence_score=80,
                reasoning=(f"Capacity rises to {cap} customers and morale is projected at {morale_after:.0f}. This "
                           f"spreads the load across more people. Each hire adds {m(1600)}/month."),
                main_risk="Onboarding slows the team for the first few weeks.",
                recommendation="Hire for the bottleneck role first and assign a clear owner for onboarding.",
                key_question="Who will onboard the new hire while still shipping?")
        if load > 1.0:
            return AgentAnalysis(
                position="CAUTION", confidence_score=76,
                reasoning=(f"The engine projects {after} customers against a team capacity of {cap} "
                           f"({ctx.employees} people). That is {load:.0%} of capacity. The current team may not have "
                           f"the execution capacity for this."),
                main_risk="Overload drives churn, slower support and burnout.",
                recommendation="Sequence it: add capacity or phase the rollout so the team isn't overloaded.",
                key_question="Who on the team absorbs the extra work, and what do they stop doing?")
        if cat == "cost" or a.get("morale_delta", 0) <= -5:
            return AgentAnalysis(
                position="CAUTION", confidence_score=70,
                reasoning=(f"Morale moves from {ctx.morale:.0f} to about {morale_after:.0f}. Cuts are survivable when "
                           f"people understand why. They become dangerous when it feels arbitrary."),
                main_risk="Losing a key employee would cost far more than the savings.",
                recommendation="Explain the decision to the team in person and protect critical roles.",
                key_question="How will you explain this to the team on Monday?")
        return AgentAnalysis(
            position="SUPPORT", confidence_score=68,
            reasoning=(f"Operationally this is executable. Load stays at {load:.0%} of capacity and morale is "
                       f"projected at {morale_after:.0f}."),
            main_risk="Execution drift without a clear owner.",
            recommendation="Name one owner and a 30-day checkpoint.",
            key_question="Who owns this, and how will we know it is on track?")
