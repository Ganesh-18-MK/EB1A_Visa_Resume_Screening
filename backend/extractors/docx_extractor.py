from docx import Document


class DocxExtractor:
    """Extracts text from .docx resumes using python-docx.

    Unlike scanned PDFs, a .docx file's text is stored directly in its XML,
    so there is no OCR step involved here -- this either finds the text or
    the document genuinely has none (e.g. it's just an embedded image).
    """

    @staticmethod
    def extract(file_path: str) -> str:
        document = Document(file_path)

        parts: list[str] = []

        for paragraph in document.paragraphs:
            if paragraph.text.strip():
                parts.append(paragraph.text)

        # Resumes frequently use tables for layout (skills grids, experience
        # tables) -- paragraph iteration alone misses that content.
        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        parts.append(cell.text)

        return "\n".join(parts).strip()
