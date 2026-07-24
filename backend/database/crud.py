from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database.models import (
    AIEvaluation,
    ApplicationStatus,
    Candidate,
    CitationSnapshot,
    QuestionnaireResponse,
    Resume,
)


def create_candidate(db: Session, candidate_id: str, full_name: str | None) -> Candidate:
    candidate = Candidate(candidate_id=candidate_id, full_name=full_name)
    db.add(candidate)
    db.flush()
    db.add(ApplicationStatus(candidate_db_id=candidate.id))
    db.commit()
    db.refresh(candidate)
    return candidate


def get_candidate(db: Session, candidate_id: str) -> Candidate | None:
    return db.scalar(select(Candidate).where(Candidate.candidate_id == candidate_id))


def update_candidate_contact(
    db: Session,
    candidate: Candidate,
    full_name: str | None,
    email: str | None,
    phone: str | None,
    country: str | None,
) -> Candidate:
    candidate.full_name = full_name or candidate.full_name
    candidate.email = email or candidate.email
    candidate.phone = phone or candidate.phone
    candidate.country = country or candidate.country
    db.commit()
    db.refresh(candidate)
    return candidate


def create_resume(
    db: Session, candidate: Candidate, file_name: str, file_path: str,
    extracted_text: str, ocr_engine: str, extraction_quality: str,
) -> Resume:
    resume = Resume(
        candidate_db_id=candidate.id,
        file_name=file_name,
        file_path=file_path,
        extracted_text=extracted_text,
        ocr_engine=ocr_engine,
        extraction_quality=extraction_quality,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume


def replace_questionnaire_answers(db: Session, candidate: Candidate, answers: dict[str, Any]) -> int:
    for response in candidate.questionnaire_responses:
        db.delete(response)
    db.flush()
    db.add_all(
        QuestionnaireResponse(candidate_db_id=candidate.id, question_key=key, answer=value)
        for key, value in answers.items()
    )
    db.commit()
    return len(answers)


def save_citation_snapshot(db: Session, candidate: Candidate, result: dict[str, Any]) -> CitationSnapshot:
    snapshot = CitationSnapshot(
        candidate_db_id=candidate.id,
        orcid=result.get("orcid"),
        citations=result.get("citations", 0),
        works=result.get("works", 0),
        h_index=result.get("h_index"),
        raw_response=result,
    )
    db.add(snapshot)
    db.commit()
    db.refresh(snapshot)
    return snapshot


def create_ai_evaluation(db: Session, candidate: Candidate, result: dict[str, Any]) -> AIEvaluation:
    evaluation = AIEvaluation(
        candidate_db_id=candidate.id,
        eligibility=result.get("overall_eligibility"),
        score=result.get("eligibility_score"),
        recommendation=result.get("summary"),
        missing_criteria=result.get("gaps"),
        ai_response=result,
    )
    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)
    return evaluation


def get_latest_ai_evaluation(db: Session, candidate: Candidate) -> AIEvaluation | None:
    return db.scalar(
        select(AIEvaluation)
        .where(AIEvaluation.candidate_db_id == candidate.id)
        .order_by(AIEvaluation.evaluated_at.desc())
    )
