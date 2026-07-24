from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.database.crud import (
    get_candidate,
    replace_questionnaire_answers,
    update_candidate_contact,
)
from backend.database.database import get_db

router = APIRouter()


class QuestionnaireSubmission(BaseModel):
    candidate_id: str = Field(min_length=1, max_length=32)
    answers: dict[str, Any] = Field(min_length=1)


@router.post("/questionnaire/submit")
def submit_questionnaire(
    submission: QuestionnaireSubmission, db: Session = Depends(get_db)
):
    candidate = get_candidate(db, submission.candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    first_name = str(submission.answers.get("firstName", "")).strip()
    last_name = str(submission.answers.get("lastName", "")).strip()
    full_name = " ".join(part for part in (first_name, last_name) if part)
    phone = " ".join(
        str(submission.answers.get(key, "")).strip()
        for key in ("phoneCode", "phone")
        if submission.answers.get(key)
    )
    update_candidate_contact(
        db,
        candidate,
        full_name=full_name or None,
        email=submission.answers.get("email"),
        phone=phone or None,
        country=submission.answers.get("countryOfBirth"),
    )
    answer_count = replace_questionnaire_answers(db, candidate, submission.answers)
    return {
        "candidate_id": candidate.candidate_id,
        "status": "saved",
        "answers_saved": answer_count,
    }
