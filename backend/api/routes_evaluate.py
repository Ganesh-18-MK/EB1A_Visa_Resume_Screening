from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.crud import (
    create_ai_evaluation,
    get_candidate,
    get_latest_ai_evaluation,
)
from backend.database.database import get_db
from backend.services.claude_service import ClaudeService

router = APIRouter()


def _citation_payload(candidate) -> dict | None:
    if not candidate.citation_snapshots:
        return None
    latest = candidate.citation_snapshots[-1]
    return {
        "citations": latest.citations,
        "works": latest.works,
        "h_index": latest.h_index,
    }


@router.post("/evaluate/{candidate_id}")
def evaluate_candidate(candidate_id: str, db: Session = Depends(get_db)):
    """Run (or re-run) the Claude EB-1A eligibility analysis for a candidate."""

    candidate = get_candidate(db, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    if not candidate.resumes:
        raise HTTPException(
            status_code=400,
            detail="Candidate has no uploaded resume to evaluate yet.",
        )

    latest_resume = candidate.resumes[-1]
    questionnaire_answers = {
        answer.question_key: answer.answer for answer in candidate.questionnaire_responses
    }

    try:
        result = ClaudeService.evaluate_candidate(
            resume_text=latest_resume.extracted_text,
            questionnaire_answers=questionnaire_answers,
            citation_data=_citation_payload(candidate),
        )
    except RuntimeError as exc:
        # Missing/invalid API key, or Claude failed to return structured output.
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    evaluation = create_ai_evaluation(db, candidate, result)

    return {
        "candidate_id": candidate.candidate_id,
        "evaluated_at": evaluation.evaluated_at,
        **result,
    }


@router.get("/evaluate/{candidate_id}")
def get_candidate_evaluation(candidate_id: str, db: Session = Depends(get_db)):
    """Fetch the most recent stored evaluation without calling Claude again."""

    candidate = get_candidate(db, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    evaluation = get_latest_ai_evaluation(db, candidate)
    if not evaluation:
        raise HTTPException(
            status_code=404,
            detail="No evaluation found for this candidate yet. POST to /evaluate/{candidate_id} first.",
        )

    return {
        "candidate_id": candidate.candidate_id,
        "evaluated_at": evaluation.evaluated_at,
        **evaluation.ai_response,
    }
