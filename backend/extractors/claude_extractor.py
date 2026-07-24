import base64
from pathlib import Path

import anthropic
import fitz  # PyMuPDF
from loguru import logger

from backend.core.config import settings
from backend.core.secrets import get_claude_api_key

# Cap on how many pages get sent to the vision fallback -- keeps cost/latency
# bounded even for long CVs. A scanned resume with more pages than this is
# unusual, and the "quality" flag returned by ExtractionService still lets a
# specialist know the read was partial.
MAX_VISION_PAGES = 10

# Render resolution: ~150 DPI is generally enough for legible text without
# producing huge images.
RENDER_ZOOM = 150 / 72


class ClaudeExtractor:
    """Fallback text extraction for scanned/image-only documents.

    Used when PyMuPDF (or python-docx) returns too little usable text -- see
    OCRValidator -- instead of relying on Tesseract OCR alone. This renders
    each page as an image and asks Claude to read it directly, which
    generally handles messy scans, unusual fonts, and multi-column resume
    layouts better than traditional OCR.
    """

    _client: anthropic.Anthropic | None = None

    @classmethod
    def _get_client(cls) -> anthropic.Anthropic:
        if cls._client is None:
            api_key = get_claude_api_key()
            if not api_key:
                raise RuntimeError(
                    "CLAUDE_API_KEY is not set (see backend/core/secrets.py "
                    "for how this is resolved). Add it before using the "
                    "Claude vision extraction fallback."
                )
            cls._client = anthropic.Anthropic(api_key=api_key)
        return cls._client

    @staticmethod
    def _render_pages_as_png(file_path: str) -> list[bytes]:
        document = fitz.open(file_path)
        matrix = fitz.Matrix(RENDER_ZOOM, RENDER_ZOOM)

        images: list[bytes] = []
        for page_number, page in enumerate(document):
            if page_number >= MAX_VISION_PAGES:
                logger.warning(
                    f"path=claude_vision file='{Path(file_path).name}' "
                    f"truncated at {MAX_VISION_PAGES} pages"
                )
                break
            pixmap = page.get_pixmap(matrix=matrix)
            images.append(pixmap.tobytes("png"))

        document.close()
        return images

    @classmethod
    def extract(cls, file_path: str) -> str:
        """Render the file's pages as images and ask Claude to transcribe them.

        Only meaningful for page-renderable formats (PDF). Callers should
        convert other formats to PDF first if they need this fallback.
        """
        client = cls._get_client()
        images = cls._render_pages_as_png(file_path)

        if not images:
            return ""

        content: list[dict] = [
            {
                "type": "text",
                "text": (
                    "The following images are the pages of a scanned resume/CV, "
                    "in order. Transcribe all of the text you can read from "
                    "them, preserving section headings and line breaks as "
                    "closely as possible. Return ONLY the transcribed text, "
                    "with no commentary, preamble, or markdown formatting."
                ),
            }
        ]

        for image_bytes in images:
            content.append(
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": base64.b64encode(image_bytes).decode("utf-8"),
                    },
                }
            )

        logger.info(
            f"path=claude_vision file='{Path(file_path).name}' "
            f"pages={len(images)} calling Claude"
        )

        response = client.messages.create(
            model=settings.CLAUDE_MODEL,
            max_tokens=4096,
            messages=[{"role": "user", "content": content}],
        )

        text_parts = [
            block.text for block in response.content if getattr(block, "type", None) == "text"
        ]
        result = "\n".join(text_parts).strip()

        logger.success(
            f"path=claude_vision file='{Path(file_path).name}' "
            f"extracted {len(result)} chars"
        )

        return result
