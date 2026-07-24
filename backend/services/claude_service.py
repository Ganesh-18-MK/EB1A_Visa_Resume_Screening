"""
Claude AI integration for EB-1A eligibility analysis.

Given a candidate's extracted resume text, questionnaire responses, and any
bibliometric data already on file (citations/H-index from OpenAlex), this
service asks Claude to evaluate the candidate against the ten EB-1A criteria
(8 CFR 204.5(h)(3)) and return a strictly structured JSON assessment.

Structured output is enforced via Claude's tool-use feature (a single
"submit_eb1a_assessment" tool with a fixed input schema) rather than by
asking the model to emit JSON in prose -- this avoids parsing failures on
malformed JSON.
"""

from __future__ import annotations

import json
from typing import Any

import anthropic
from loguru import logger

from backend.core.config import settings
from backend.core.constants import EB1A_CRITERIA, MINIMUM_CRITERIA_REQUIRED
from backend.core.secrets import get_claude_api_key
from backend.schemas.evaluation import DISCLAIMER

# Only send Claude what it needs from the resume. Long resumes (multi-page
# CVs with full publication lists) are common for EB-1A candidates, so this
# is generous, but still bounded to keep latency/cost predictable.
MAX_RESUME_CHARS = 15000

_ASSESSMENT_TOOL: dict[str, Any] = {
    "name": "submit_eb1a_assessment",
    "description": (
        "Submit the structured EB-1A eligibility assessment for this candidate."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "overall_eligibility": {
                "type": "string",
                "enum": [
                    "Strong Candidate",
                    "Possible Candidate",
                    "Not Yet Eligible",
                    "Insufficient Information",
                ],
                "description": "Overall preliminary read on the candidate's EB-1A eligibility.",
            },
            "eligibility_score": {
                "type": "integer",
                "minimum": 0,
                "maximum": 100,
                "description": "Overall strength of the case, 0-100.",
            },
            "criteria": {
                "type": "array",
                "description": "One entry for EACH of the 10 EB-1A criteria, in the order provided.",
                "items": {
                    "type": "object",
                    "properties": {
                        "key": {"type": "string"},
                        "title": {"type": "string"},
                        "met": {
                            "type": "boolean",
                            "description": "Whether the evidence provided appears to satisfy this criterion.",
                        },
                        "confidence": {
                            "type": "string",
                            "enum": ["low", "medium", "high"],
                        },
                        "evidence": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Specific evidence found in the resume/questionnaire supporting this criterion. Empty if none.",
                        },
                        "reasoning": {
                            "type": "string",
                            "description": "Brief explanation of why the criterion is or is not met.",
                        },
                    },
                    "required": ["key", "title", "met", "confidence", "evidence", "reasoning"],
                },
            },
            "strengths": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Key strengths of the case overall.",
            },
            "gaps": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Missing evidence or weaknesses that a specialist should follow up on.",
            },
            "recommended_next_steps": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Concrete next steps for the immigration specialist or candidate.",
            },
            "summary": {
                "type": "string",
                "description": "2-4 sentence plain-language summary of the assessment.",
            },
        },
        "required": [
            "overall_eligibility",
            "eligibility_score",
            "criteria",
            "strengths",
            "gaps",
            "recommended_next_steps",
            "summary",
        ],
    },
}


class ClaudeService:
    """Thin wrapper around the Anthropic API for EB-1A candidate evaluation."""

    _client: anthropic.Anthropic | None = None

    @classmethod
    def _get_client(cls) -> anthropic.Anthropic:
        if cls._client is None:
            api_key = get_claude_api_key()
            if not api_key:
                raise RuntimeError(
                    "CLAUDE_API_KEY is not set (see backend/core/secrets.py "
                    "for how this is resolved). Add it before running an "
                    "evaluation."
                )
            cls._client = anthropic.Anthropic(api_key=api_key)
        return cls._client

    @staticmethod
    def _build_prompt(
        resume_text: str,
        questionnaire_answers: dict[str, Any],
        citation_data: dict[str, Any] | None,
    ) -> str:
        criteria_block = "\n".join(
            f"{i}. [{c['key']}] {c['title']} ({c['cfr_citation']})\n"
            f"   Regulatory language: {c['description']}\n"
            f"   Typical evidence: {c['evidence_examples']}"
            for i, c in enumerate(EB1A_CRITERIA, start=1)
        )

        if citation_data:
            citation_block = (
                f"- Citations: {citation_data.get('citations', 'N/A')}\n"
                f"- Publications: {citation_data.get('works', 'N/A')}\n"
                f"- H-Index: {citation_data.get('h_index', 'N/A')}\n"
                "- Source: OpenAlex"
            )
        else:
            citation_block = "No bibliometric/citation record is on file for this candidate."

        answers_block = (
            json.dumps(questionnaire_answers, indent=2, default=str)
            if questionnaire_answers
            else "No eligibility questionnaire has been submitted yet."
        )

        resume_excerpt = resume_text[:MAX_RESUME_CHARS] if resume_text else "No resume text was extracted."

        return f"""You are assisting an immigration law firm with a preliminary, non-binding screening \
of a candidate for the EB-1A "Alien of Extraordinary Ability" immigration category.

## Legal Standard
Under 8 CFR 204.5(h)(3), a petitioner must satisfy at least {MINIMUM_CRITERIA_REQUIRED} of the following \
10 criteria (or offer comparable evidence). USCIS then separately weighs the totality of the evidence \
(a "final merits determination") to decide whether it shows sustained national or international acclaim \
and that the candidate is among the small percentage at the very top of their field.

## The 10 EB-1A Criteria
{criteria_block}

## Candidate Resume (extracted text)
\"\"\"
{resume_excerpt}
\"\"\"

## Bibliometric / Citation Data
{citation_block}

## Eligibility Questionnaire Responses
{answers_block}

## Your Task
Evaluate this candidate against EACH of the 10 criteria above using ONLY the evidence given -- do not \
assume or invent facts not present in the resume, citation data, or questionnaire. For every criterion, \
determine whether it appears met, how confident you are, the specific supporting evidence (or state there \
is none), and brief reasoning. Then provide an overall eligibility read, a 0-100 eligibility score, key \
strengths, gaps/missing evidence a specialist should probe further, recommended next steps, and a short \
plain-language summary. Be conservative: meeting the minimum criteria count does not by itself mean \
"Strong Candidate" -- weigh the quality and significance of the evidence as USCIS would. Call the \
submit_eb1a_assessment tool with your findings."""

    @classmethod
    def evaluate_candidate(
        cls,
        resume_text: str,
        questionnaire_answers: dict[str, Any] | None = None,
        citation_data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Run the full EB-1A evaluation and return a dict matching EligibilityAssessment."""

        client = cls._get_client()
        prompt = cls._build_prompt(resume_text, questionnaire_answers or {}, citation_data)

        logger.info("Sending candidate profile to Claude for EB-1A evaluation...")

        response = client.messages.create(
            model=settings.CLAUDE_MODEL,
            max_tokens=4096,
            tools=[_ASSESSMENT_TOOL],
            tool_choice={"type": "tool", "name": "submit_eb1a_assessment"},
            messages=[{"role": "user", "content": prompt}],
        )

        for block in response.content:
            if getattr(block, "type", None) == "tool_use" and block.name == "submit_eb1a_assessment":
                result = dict(block.input)
                result["criteria_met_count"] = sum(
                    1 for c in result.get("criteria", []) if c.get("met")
                )
                result["disclaimer"] = DISCLAIMER
                logger.success(
                    f"Claude EB-1A assessment complete: "
                    f"{result.get('overall_eligibility')} "
                    f"({result['criteria_met_count']}/10 criteria met, "
                    f"score {result.get('eligibility_score')})"
                )
                return result

        raise RuntimeError("Claude did not return a structured EB-1A assessment.")
