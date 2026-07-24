import re
from typing import Any

from loguru import logger

# ---------------------------------------------------------------------------
# Rule-based (non-LLM) questionnaire pre-fill.
#
# Extracts only what can be read directly off the resume text with plain
# regex/heuristics -- no Claude call, no cost. Judgment-based questions
# (visa category recommendation, whether current work "aligns" with the
# intended field, future publishing intent, etc.) are intentionally left
# out here; those need either the candidate's own input or, later, an LLM
# pass with clear reasoning attached.
# ---------------------------------------------------------------------------

EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_PATTERN = re.compile(r"\+?\d[\d\s().-]{7,}\d")

DEGREE_TYPES = r"Ph\.?D\.?|M\.?S\.?|M\.?A\.?|B\.?S\.?|B\.?E\.?|B\.?A\.?|MBA|M\.?Eng\.?|B\.?Tech\.?|M\.?Tech\.?"
DEGREE_PATTERN = re.compile(
    rf"(?P<type>{DEGREE_TYPES}),?\s+"
    r"(?P<major>[A-Za-z& ]+?)\s*[-—]\s*"
    r"(?P<university>[A-Za-z.& ]+?),?\s*"
    r"(?P<year>\d{4})"
)

CURRENT_ROLE_PATTERN = re.compile(
    r"(?P<title>[A-Za-z][A-Za-z /&,.'-]*?)\s*\|\s*"
    r"(?P<company>[A-Za-z][A-Za-z0-9 &,.'-]*?)\s+"
    r"\d{4}\s*[–-]\s*Present",
    re.IGNORECASE,
)

YEAR_PATTERN = re.compile(r"\b(19\d{2}|20\d{2})\b")

PATENT_KEYWORDS = re.compile(r"\bpatent(s|ed|ing)?\b", re.IGNORECASE)
FUNDING_KEYWORDS = re.compile(
    r"\b(grant(s|ed)?|funded|funding|sponsored research|fellowship|NSF|NIH|NIH-funded)\b",
    re.IGNORECASE,
)
PEER_REVIEW_KEYWORDS = re.compile(
    r"\b(peer review(er)?|reviewer for|editorial board|program committee|review panel)\b",
    re.IGNORECASE,
)

# How far back (characters) to look before a keyword match for a negation
# cue -- e.g. "no formal awards, patents, or national recognition" should
# NOT count as a "Yes" for patents just because the word appears.
NEGATION_WINDOW_CHARS = 40
NEGATION_WORDS = re.compile(r"\b(no|not|none|never|n/a|without|zero)\b", re.IGNORECASE)

# Section header that, if present, we search near for a "most recent
# publication year" instead of scanning the whole document (which would
# pick up unrelated years like graduation dates).
PUBLICATIONS_HEADER_PATTERN = re.compile(
    r"(PUBLICATIONS?|RESEARCH|PAPERS?)\b", re.IGNORECASE
)

# Maps degree-major keywords to the exact dropdown option text in the
# candidate portal's "Field of Study" select (frontend/updated.html).
# Order matters: more specific patterns are checked first so e.g.
# "biochemistry" is caught before the generic "chemistry" pattern, and
# "computer engineering" is caught before the generic "engineering" one.
FIELD_OF_STUDY_RULES: list[tuple[re.Pattern, str]] = [
    (re.compile(r"agricultur", re.IGNORECASE), "Agricultural Sciences"),
    (re.compile(r"biochemistry", re.IGNORECASE), "Biology & Biochemistry"),
    (re.compile(r"molecular biology|genetics", re.IGNORECASE), "Molecular Biology & Genetics"),
    (re.compile(r"\bbiology\b", re.IGNORECASE), "Biology & Biochemistry"),
    (re.compile(r"clinical medicine|\bmedicine\b|\bmedical\b", re.IGNORECASE), "Clinical Medicine"),
    (
        re.compile(
            r"computer science|software engineering|informatics|computer engineering",
            re.IGNORECASE,
        ),
        "Computer Science",
    ),
    (
        re.compile(r"economics|business administration|\bfinance\b|\bmba\b", re.IGNORECASE),
        "Economics & Business",
    ),
    (re.compile(r"environment|ecology", re.IGNORECASE), "Environment/Ecology"),
    (re.compile(r"geoscience|geology|earth science", re.IGNORECASE), "Geosciences"),
    (re.compile(r"immunolog", re.IGNORECASE), "Immunology"),
    (re.compile(r"materials science", re.IGNORECASE), "Materials Science"),
    (re.compile(r"\bmathematics\b|applied math", re.IGNORECASE), "Mathematics"),
    (re.compile(r"microbiolog", re.IGNORECASE), "Microbiology"),
    (re.compile(r"neuroscience|neurobiology", re.IGNORECASE), "Neuroscience & Behavior"),
    (re.compile(r"pharmacology|toxicology", re.IGNORECASE), "Pharmacology & Toxicology"),
    (re.compile(r"\bphysics\b", re.IGNORECASE), "Physics"),
    (
        re.compile(r"plant science|animal science|agronomy|zoology|botany", re.IGNORECASE),
        "Plant & Animal Science",
    ),
    (re.compile(r"psychiatry|psycholog", re.IGNORECASE), "Psychiatry/Psychology"),
    (
        re.compile(r"social science|sociology|anthropology|political science", re.IGNORECASE),
        "Social Sciences",
    ),
    (re.compile(r"chemistry", re.IGNORECASE), "Chemistry"),
    (re.compile(r"\bengineering\b", re.IGNORECASE), "Engineering"),
]


class QuestionnairePrefillService:
    """Builds a best-effort questionnaire pre-fill from resume text alone,
    using only regex/heuristics -- no Claude/LLM call involved.

    Every field is a suggestion for the candidate to review, not a final
    answer -- resume phrasing varies too much for this to be authoritative.
    """

    @staticmethod
    def build_prefill(
        resume_text: str,
        full_name: str | None,
        citation_snapshot: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        text = resume_text or ""

        first_name, last_name = QuestionnairePrefillService._split_name(full_name)

        email_match = EMAIL_PATTERN.search(text)
        phone_match = PHONE_PATTERN.search(text)

        degrees = [
            {
                "type": m.group("type").rstrip(","),
                "major": m.group("major").strip(),
                "university": m.group("university").strip(),
                "year": m.group("year"),
            }
            for m in DEGREE_PATTERN.finditer(text)
        ]

        role_match = CURRENT_ROLE_PATTERN.search(text)

        publications_count = None
        most_recent_publication_year = None
        if citation_snapshot:
            publications_count = citation_snapshot.get("works")

        if most_recent_publication_year is None:
            most_recent_publication_year = QuestionnairePrefillService._most_recent_year_near(
                text, PUBLICATIONS_HEADER_PATTERN
            )

        field_of_study = QuestionnairePrefillService._infer_field_of_study(degrees)

        prefill = {
            "firstName": first_name,
            "lastName": last_name,
            "email": email_match.group(0) if email_match else None,
            "phone": phone_match.group(0) if phone_match else None,
            "degrees": degrees,
            "fieldOfStudy": field_of_study,
            "employed": "Yes" if role_match else None,
            "position": role_match.group("title").strip() if role_match else None,
            "institution": role_match.group("company").strip() if role_match else None,
            "patents": QuestionnairePrefillService._keyword_present(text, PATENT_KEYWORDS),
            "funding": QuestionnairePrefillService._keyword_present(text, FUNDING_KEYWORDS),
            "reviewed": QuestionnairePrefillService._keyword_present(text, PEER_REVIEW_KEYWORDS),
            "publicationsCount": publications_count,
            "recentPublicationYear": most_recent_publication_year,
        }

        logger.info(
            "path=questionnaire_prefill "
            f"fields_found={sum(1 for v in prefill.values() if v not in (None, [], 'No'))}/"
            f"{len(prefill)}"
        )

        return prefill

    @staticmethod
    def _split_name(full_name: str | None) -> tuple[str | None, str | None]:
        if not full_name:
            return None, None

        parts = full_name.strip().split()
        if not parts:
            return None, None
        if len(parts) == 1:
            return parts[0], None

        return parts[0], " ".join(parts[1:])

    @staticmethod
    def _keyword_present(text: str, pattern: re.Pattern) -> str:
        """Returns "Yes" only if at least one match isn't immediately preceded
        by a negation word (e.g. "no patents", "not funded"). Still a
        heuristic, not a guarantee -- but avoids the most common false
        positive of flipping "no X" into a "Yes" for X.
        """
        for match in pattern.finditer(text):
            window_start = max(0, match.start() - NEGATION_WINDOW_CHARS)
            preceding_text = text[window_start:match.start()]
            if not NEGATION_WORDS.search(preceding_text):
                return "Yes"
        return "No"

    @staticmethod
    def _infer_field_of_study(degrees: list[dict[str, str]]) -> str | None:
        """Matches the candidate's degree major(s) against the fixed "Field
        of Study" dropdown options. Deliberately only searches parsed degree
        majors (not the whole resume) -- that's the highest-precision
        signal available; scanning the full text risks false matches on
        incidental words (e.g. "engineering" in "reverse-engineered a bug").
        Returns None rather than guessing if nothing lines up confidently.
        """
        majors_text = " ".join(d.get("major", "") for d in degrees).strip()
        if not majors_text:
            return None

        for pattern, field_value in FIELD_OF_STUDY_RULES:
            if pattern.search(majors_text):
                return field_value

        return None

    @staticmethod
    def _most_recent_year_near(text: str, header_pattern: re.Pattern) -> str | None:
        header_match = header_pattern.search(text)

        # Search a window after the section header if we found one, else
        # fall back to scanning the whole document.
        window = text[header_match.start():] if header_match else text

        years = [int(y) for y in YEAR_PATTERN.findall(window)]
        return str(max(years)) if years else None
