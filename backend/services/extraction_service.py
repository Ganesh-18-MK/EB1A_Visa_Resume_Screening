import asyncio
from pathlib import Path

from loguru import logger

from backend.extractors.claude_extractor import ClaudeExtractor
from backend.extractors.docx_extractor import DocxExtractor
from backend.extractors.libreoffice_converter import (
    LibreOfficeConversionError,
    LibreOfficeConverter,
)
from backend.extractors.pymupdf_extractor import PyMuPDFExtractor
from backend.utils.ocr_validator import OCRValidator


class ExtractionService:
    """Routes an uploaded resume to the right extractor based on file type:

        .pdf  -> PyMuPDF, falling back to Claude vision if the PDF is
                 scanned/image-only (PyMuPDF doesn't error on those, it just
                 returns little/no text -- so the fallback trigger is a
                 content-length check, not an exception).
        .docx -> python-docx directly.
        .doc  -> converted to .docx via a headless LibreOffice subprocess
                 first, then python-docx.

    Every path logs which route a given file took, so we can see what
    clients actually send in practice.
    """

    @staticmethod
    async def extract(file_path: str) -> dict:
        extension = Path(file_path).suffix.lower()
        filename = Path(file_path).name

        if extension == ".pdf":
            return await ExtractionService._extract_pdf(file_path, filename)

        if extension == ".docx":
            return ExtractionService._extract_docx(file_path, filename)

        if extension == ".doc":
            return await ExtractionService._extract_doc(file_path, filename)

        logger.warning(f"path=unsupported file='{filename}' extension='{extension}'")
        return {"engine": "unsupported", "quality": "poor", "text": ""}

    # ------------------------------------------------------------------
    # .pdf
    # ------------------------------------------------------------------
    @staticmethod
    async def _extract_pdf(file_path: str, filename: str) -> dict:
        text = PyMuPDFExtractor.extract(file_path)

        if OCRValidator.is_valid(text):
            logger.info(f"path=pymupdf file='{filename}' chars={len(text)} quality=good")
            return {"engine": "PyMuPDF", "quality": "good", "text": text}

        logger.info(
            f"path=pymupdf file='{filename}' chars={len(text)} "
            f"below threshold, falling back to Claude vision"
        )
        return await ExtractionService._vision_fallback(file_path, filename, base_engine="PyMuPDF")

    # ------------------------------------------------------------------
    # .docx
    # ------------------------------------------------------------------
    @staticmethod
    def _extract_docx(file_path: str, filename: str) -> dict:
        text = DocxExtractor.extract(file_path)
        quality = "good" if OCRValidator.is_valid(text) else "poor"

        logger.info(f"path=docx file='{filename}' chars={len(text)} quality={quality}")
        return {"engine": "python-docx", "quality": quality, "text": text}

    # ------------------------------------------------------------------
    # .doc
    # ------------------------------------------------------------------
    @staticmethod
    async def _extract_doc(file_path: str, filename: str) -> dict:
        try:
            converted_path = await LibreOfficeConverter.convert_to_docx(file_path)
        except LibreOfficeConversionError as exc:
            logger.error(f"path=libreoffice file='{filename}' error='{exc}'")
            return {"engine": "LibreOffice", "quality": "poor", "text": ""}

        text = DocxExtractor.extract(converted_path)
        quality = "good" if OCRValidator.is_valid(text) else "poor"

        logger.info(
            f"path=libreoffice+docx file='{filename}' chars={len(text)} quality={quality}"
        )
        return {"engine": "LibreOffice+python-docx", "quality": quality, "text": text}

    # ------------------------------------------------------------------
    # Claude vision fallback (scanned/image-only PDFs)
    # ------------------------------------------------------------------
    @staticmethod
    async def _vision_fallback(file_path: str, filename: str, base_engine: str) -> dict:
        try:
            # ClaudeExtractor makes a blocking network call -- run it off
            # the event loop thread so a slow Claude response can't stall
            # other requests being served by this worker.
            text = await asyncio.to_thread(ClaudeExtractor.extract, file_path)
        except RuntimeError as exc:
            # Most likely a missing/invalid CLAUDE_API_KEY -- degrade
            # gracefully rather than failing the whole upload.
            logger.error(f"path=claude_vision file='{filename}' error='{exc}'")
            return {"engine": base_engine, "quality": "poor", "text": ""}

        quality = "good" if OCRValidator.is_valid(text) else "poor"

        logger.info(f"path=claude_vision file='{filename}' chars={len(text)} quality={quality}")

        return {
            "engine": f"{base_engine}+ClaudeVision",
            "quality": quality,
            "text": text,
        }
