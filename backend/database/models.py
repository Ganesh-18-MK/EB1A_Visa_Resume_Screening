from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Candidate(Base):
    __tablename__ = "candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidate_id: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    full_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )

    resumes: Mapped[list[Resume]] = relationship(back_populates="candidate", cascade="all, delete-orphan")
    questionnaire_responses: Mapped[list[QuestionnaireResponse]] = relationship(
        back_populates="candidate", cascade="all, delete-orphan"
    )
    citation_snapshots: Mapped[list[CitationSnapshot]] = relationship(
        back_populates="candidate", cascade="all, delete-orphan"
    )


class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidate_db_id: Mapped[int] = mapped_column(ForeignKey("candidates.id"), index=True)
    file_name: Mapped[str] = mapped_column(String(255))
    file_path: Mapped[str] = mapped_column(Text)
    extracted_text: Mapped[str] = mapped_column(Text)
    ocr_engine: Mapped[str | None] = mapped_column(String(50), nullable=True)
    extraction_quality: Mapped[str | None] = mapped_column(String(20), nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    candidate: Mapped[Candidate] = relationship(back_populates="resumes")


class QuestionnaireResponse(Base):
    __tablename__ = "questionnaire_responses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidate_db_id: Mapped[int] = mapped_column(ForeignKey("candidates.id"), index=True)
    question_key: Mapped[str] = mapped_column(String(100))
    answer: Mapped[Any] = mapped_column(JSON)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    candidate: Mapped[Candidate] = relationship(back_populates="questionnaire_responses")


class CitationSnapshot(Base):
    __tablename__ = "citation_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidate_db_id: Mapped[int] = mapped_column(ForeignKey("candidates.id"), index=True)
    source: Mapped[str] = mapped_column(String(50), default="OpenAlex")
    orcid: Mapped[str | None] = mapped_column(String(255), nullable=True)
    citations: Mapped[int] = mapped_column(Integer, default=0)
    works: Mapped[int] = mapped_column(Integer, default=0)
    h_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    raw_response: Mapped[dict[str, Any]] = mapped_column(JSON)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    candidate: Mapped[Candidate] = relationship(back_populates="citation_snapshots")


class AIEvaluation(Base):
    __tablename__ = "ai_evaluations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidate_db_id: Mapped[int] = mapped_column(ForeignKey("candidates.id"), index=True)
    eligibility: Mapped[str | None] = mapped_column(String(50), nullable=True)
    score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    recommendation: Mapped[str | None] = mapped_column(Text, nullable=True)
    missing_criteria: Mapped[list[Any] | None] = mapped_column(JSON, nullable=True)
    ai_response: Mapped[dict[str, Any]] = mapped_column(JSON)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class ApplicationStatus(Base):
    __tablename__ = "application_statuses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidate_db_id: Mapped[int] = mapped_column(ForeignKey("candidates.id"), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(50), default="Submitted", index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
