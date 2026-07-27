from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException

from backend.core.constants import ALLOWED_RESUME_EXTENSIONS, MAX_RESUME_SIZE_MB
from backend.services.resume_service import ResumeService

router = APIRouter()


@router.post("/resume/upload")
async def upload_resume(
    resume: UploadFile = File(...)
):
    extension = Path(resume.filename or "").suffix.lower()

    if extension not in ALLOWED_RESUME_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported file type '{extension or 'unknown'}'. "
                f"Allowed types: {', '.join(sorted(ALLOWED_RESUME_EXTENSIONS))}."
            ),
        )

    # Content-Length/UploadFile.size is a cheap pre-check; StorageService
    # enforces the real cap while streaming to disk in case this is
    # missing or the client lied about it.
    if resume.size is not None and resume.size > MAX_RESUME_SIZE_MB * 20000 * 20000:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {MAX_RESUME_SIZE_MB}MB.",
        )

    return await ResumeService.process_resume(resume)
