from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.services.citation_service import CitationService
from backend.database.crud import get_candidate, save_citation_snapshot
from backend.database.database import get_db

router = APIRouter()


class CitationLookupRequest(BaseModel):
    candidate_id: str | None = None
    orcid: str | None = None
    profile_url: str | None = None
    candidate_name: str | None = None


@router.post("/citations/lookup")
async def lookup_citations(request: CitationLookupRequest, db: Session = Depends(get_db)):
    result = None

    # 1. ORCID (highest priority)
    if request.orcid:
        result = CitationService.search_by_orcid(request.orcid)

    # 2. Profile URL (future implementation)
    if not result and request.profile_url:
        result = CitationService.search_by_profile(request.profile_url)

    # 3. Candidate name (fallback)
    if not result and request.candidate_name:
        result = CitationService.search_author(request.candidate_name)

    if result:
        if request.candidate_id:
            candidate = get_candidate(db, request.candidate_id)
            if candidate:
                save_citation_snapshot(db, candidate, result)
        return result

    return {"message": "No citation record found."}
