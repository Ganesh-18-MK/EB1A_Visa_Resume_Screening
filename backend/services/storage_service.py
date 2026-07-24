from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile
from loguru import logger

from backend.core.constants import MAX_RESUME_SIZE_BYTES, MAX_RESUME_SIZE_MB

UPLOAD_DIR = Path("backend/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 1024 * 1024  # 1 MB per chunk while streaming to disk


class StorageService:

    @staticmethod
    async def save_resume(file: UploadFile):

        extension = Path(file.filename).suffix

        candidate_id = f"EB1A-{uuid4().hex[:8]}"

        filename = f"{candidate_id}{extension}"

        file_path = UPLOAD_DIR / filename

        total_bytes = 0

        # Stream to disk in chunks and enforce the size cap for real, rather
        # than trusting the client-supplied Content-Length header.
        with open(file_path, "wb") as buffer:
            while chunk := await file.read(CHUNK_SIZE):
                total_bytes += len(chunk)

                if total_bytes > MAX_RESUME_SIZE_BYTES:
                    buffer.close()
                    file_path.unlink(missing_ok=True)
                    logger.warning(
                        f"Rejected upload '{file.filename}': exceeded "
                        f"{MAX_RESUME_SIZE_MB}MB cap during streaming."
                    )
                    raise HTTPException(
                        status_code=413,
                        detail=f"File too large. Maximum size is {MAX_RESUME_SIZE_MB}MB.",
                    )

                buffer.write(chunk)

        return candidate_id, filename, str(file_path)
