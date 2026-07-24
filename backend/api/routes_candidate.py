from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.crud import get_candidate, get_latest_ai_evaluation
from backend.database.database import get_db

router = APIRouter()


@router.get("/candidates/{candidate_id}")
def get_candidate_record(candidate_id: str, db: Session = Depends(get_db)):
    candidate = get_candidate(db, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    evaluation = get_latest_ai_evaluation(db, candidate)

    return {
        "candidate_id": candidate.candidate_id,
        "full_name": candidate.full_name,
        "email": candidate.email,
        "phone": candidate.phone,
        "country": candidate.country,
        "created_at": candidate.created_at,
        "resumes": [
            {
                "file_name": resume.file_name,
                "ocr_engine": resume.ocr_engine,
                "quality": resume.extraction_quality,
                "uploaded_at": resume.uploaded_at,
            }
            for resume in candidate.resumes
        ],
        "questionnaire_answers": {
            answer.question_key: answer.answer for answer in candidate.questionnaire_responses
        },
        "ai_evaluation": (
            {
                "eligibility": evaluation.eligibility,
                "score": evaluation.score,
                "recommendation": evaluation.recommendation,
                "missing_criteria": evaluation.missing_criteria,
                "evaluated_at": evaluation.evaluated_at,
            }
            if evaluation
            else None
        ),
    }
