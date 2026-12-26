"""Pydantic models for agent I/O. Every LLM output is validated against these."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

Position = Literal["SUPPORT", "OPPOSE", "CAUTION"]
Source = Literal["LIVE", "DEMO", "FALLBACK"]


class AgentAnalysis(BaseModel):
    """The structure an agent (LLM or deterministic) must return."""
    position: Position
    reasoning: str = Field(min_length=10, max_length=900)
    main_risk: str = Field(min_length=3, max_length=400)
    recommendation: str = Field(min_length=3, max_length=500)
    confidence_score: int = Field(ge=0, le=100)
    key_question: Optional[str] = Field(default=None, max_length=300)

    @field_validator("position", mode="before")
    @classmethod
    def _norm_position(cls, v):
        v = str(v).strip().upper()
        return {"CHALLENGE": "CAUTION", "OPPOSED": "OPPOSE", "SUPPORTS": "SUPPORT", "CAUTIOUS": "CAUTION"}.get(v, v)

    @field_validator("confidence_score", mode="before")
    @classmethod
    def _norm_conf(cls, v):
        try:
            f = float(v)
        except (TypeError, ValueError):
            raise ValueError("confidence_score must be a number")
        if 0 < f <= 1:
            f *= 100
        return int(round(f))


class AgentResponse(AgentAnalysis):
    agent_key: str
    agent_name: str
    role: str
    source: Source
    error: Optional[str] = None


class BoardContext(BaseModel):
    """Structured context the orchestrator prepares for every agent (STEP 2)."""
    company_name: str
    industry: str
    strategy: str
    month: int
    cash: float
    revenue: float
    expenses: float
    net_burn: float
    runway_label: str
    customers: int
    employees: int
    morale: float
    quality: float
    health: float
    arpc: float
    churn_rate: float
    team_capacity: int
    scenario_title: str
    scenario_situation: str
    proposal: str
    ceo_reasoning: str
    action: dict
    projection: dict  # deterministic engine preview, so agents argue about real numbers

    def for_prompt(self) -> dict:
        return self.model_dump()


class BoardSummary(BaseModel):
    support: int
    oppose: int
    caution: int
    disagreements: list[str]
    strongest_financial_objection: str
    strongest_growth_argument: str
    most_important_risk: str
    key_question: str
    consensus: str
    mode: str


class PitchDimension(BaseModel):
    score: int = Field(ge=0, le=100)
    comment: str = Field(min_length=3, max_length=400)


class PitchEvaluation(BaseModel):
    problem_clarity: PitchDimension
    market_opportunity: PitchDimension
    business_model: PitchDimension
    financial_sustainability: PitchDimension
    execution_strategy: PitchDimension
    strengths: list[str] = Field(min_length=1, max_length=6)
    weaknesses: list[str] = Field(min_length=1, max_length=6)
    questions: list[str] = Field(min_length=1, max_length=6)
    improvements: list[str] = Field(min_length=1, max_length=6)

    def dimension_scores(self) -> dict[str, int]:
        return {"Problem clarity": self.problem_clarity.score, "Market opportunity": self.market_opportunity.score,
                "Business model": self.business_model.score,
                "Financial sustainability": self.financial_sustainability.score,
                "Execution strategy": self.execution_strategy.score}
