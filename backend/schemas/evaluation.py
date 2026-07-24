from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

DISCLAIMER = (
    "This is an AI-generated preliminary assessment for internal screening "
    "purposes only. It does not constitute legal advice and does not "
    "guarantee any immigration outcome. Final eligibility must be "
    "determined by a licensed immigration attorney."
)

OverallEligibility = Literal[
    "Strong Candidate",
    "Possible Candidate",
    "Not Yet Eligible",
    "Insufficient Information",
]

Confidence = Literal["low", "medium", "high"]


class CriterionResult(BaseModel):
    key: str
    title: str
    met: bool
    confidence: Confidence
    evidence: list[str] = Field(default_factory=list)
    reasoning: str


class EligibilityAssessment(BaseModel):
    overall_eligibility: OverallEligibility
    eligibility_score: int = Field(ge=0, le=100)
    criteria_met_count: int = Field(ge=0, le=10)
    criteria: list[CriterionResult]
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    recommended_next_steps: list[str] = Field(default_factory=list)
    summary: str
    disclaimer: str = DISCLAIMER


class EligibilityAssessmentResponse(EligibilityAssessment):
    candidate_id: str
    evaluated_at: datetime | None = None
