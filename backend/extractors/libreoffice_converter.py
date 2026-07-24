import asyncio
import shutil
import tempfile
from pathlib import Path

from loguru import logger

from backend.core.config import settings
from backend.core.constants import CONVERSION_TIMEOUT_SECONDS


class LibreOfficeConversionError(Exception):
    """Raised when a LibreOffice conversion fails or times out."""


class LibreOfficeConverter:
    """Converts legacy .doc files to .docx via a headless LibreOffice
    subprocess, so the rest of the pipeline can reuse DocxExtractor.

    This deliberately runs as an isolated subprocess rather than living
    in-process with the main API: LibreOffice is heavy to start, so keeping
    it out of the main app means it never slows down API cold starts, and a
    hung/bad conversion can be killed on its own timeout without taking a
    request thread down with it.
    """

    @staticmethod
    async def convert_to_docx(file_path: str) -> str:
        source = Path(file_path)

        if not source.exists():
            raise LibreOfficeConversionError(f"File not found: {file_path}")

        with tempfile.TemporaryDirectory() as tmp_dir:
            command = [
                settings.LIBREOFFICE_PATH,
                "--headless",
                "--norestore",
                "--convert-to", "docx",
                "--outdir", tmp_dir,
                str(source),
            ]

            logger.info(f"path=libreoffice_convert file='{source.name}' starting")

            try:
                process = await asyncio.create_subprocess_exec(
                    *command,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
            except FileNotFoundError as exc:
                logger.error(
                    f"path=libreoffice_convert file='{source.name}' "
                    f"error='LibreOffice binary not found at "
                    f"{settings.LIBREOFFICE_PATH!r}'"
                )
                raise LibreOfficeConversionError(
                    "LibreOffice is not installed, or LIBREOFFICE_PATH is misconfigured."
                ) from exc

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(), timeout=CONVERSION_TIMEOUT_SECONDS
                )
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
                logger.error(
                    f"path=libreoffice_convert file='{source.name}' "
                    f"error='timed out after {CONVERSION_TIMEOUT_SECONDS}s'"
                )
                raise LibreOfficeConversionError(
                    f"Conversion timed out after {CONVERSION_TIMEOUT_SECONDS}s."
                )

            if process.returncode != 0:
                logger.error(
                    f"path=libreoffice_convert file='{source.name}' "
                    f"error='exit {process.returncode}: "
                    f"{stderr.decode(errors='ignore').strip()}'"
                )
                raise LibreOfficeConversionError(
                    "LibreOffice failed to convert the document."
                )

            converted_path = Path(tmp_dir) / f"{source.stem}.docx"

            if not converted_path.exists():
                logger.error(
                    f"path=libreoffice_convert file='{source.name}' "
                    f"error='no output file produced'"
                )
                raise LibreOfficeConversionError(
                    "LibreOffice reported success but produced no output file."
                )

            # Copy the converted file out before the temp dir is cleaned up.
            destination = source.with_suffix(".docx")
            shutil.copy(str(converted_path), str(destination))

            logger.success(
                f"path=libreoffice_convert file='{source.name}' -> '{destination.name}'"
            )

            return str(destination)
