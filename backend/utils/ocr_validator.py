from backend.core.constants import MIN_EXTRACTED_TEXT_CHARS


class OCRValidator:
    """Decides whether extracted text is usable, or whether the source file
    should be routed to a fallback extraction path (OCR / Claude vision).

    PyMuPDF does not raise an exception on a scanned/image-only PDF -- it
    just returns little or no text. So the fallback trigger here is a
    simple content-length check rather than relying on exceptions, and
    rather than requiring an email/phone match (real resumes sometimes
    keep contact info in a header image or a table PyMuPDF renders oddly,
    which shouldn't by itself force a much slower OCR/vision fallback).
    """

    MIN_TEXT_LENGTH = MIN_EXTRACTED_TEXT_CHARS

    @staticmethod
    def is_valid(text: str) -> bool:
        if not text:
            return False

        return len(text.strip()) >= OCRValidator.MIN_TEXT_LENGTH
