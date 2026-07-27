"""
EB-1A Knowledge Base
=====================

Structured reference data describing the ten regulatory criteria for the
EB-1A "Alien of Extraordinary Ability" classification (8 CFR 204.5(h)(3)).

A petitioner must meet at least THREE of these ten criteria (or provide a
single piece of "comparable evidence" if a criterion does not readily apply
to their field), and USCIS then performs a "final merits determination" of
the totality of the evidence to decide whether it demonstrates sustained
national or international acclaim and that the person is among the small
percentage at the very top of their field.

This module is the single source of truth for the criteria list. It is
consumed by ClaudeService to build the evaluation prompt, and can also be
used by the frontend/admin dashboard to render a consistent checklist.
"""

from __future__ import annotations

# Minimum number of the ten criteria required to meet the initial evidentiary
# threshold under 8 CFR 204.5(h)(3). Meeting the minimum does not guarantee
# approval -- USCIS still applies the final merits determination.
MINIMUM_CRITERIA_REQUIRED = 3

EB1A_CRITERIA: list[dict[str, str]] = [
    {
        "key": "awards",
        "title": "Nationally or Internationally Recognized Awards",
        "cfr_citation": "8 CFR 204.5(h)(3)(i)",
        "description": (
            "Documentation of the alien's receipt of lesser nationally or "
            "internationally recognized prizes or awards for excellence in "
            "the field of endeavor."
        ),
        "evidence_examples": (
            "Named research/industry awards, best-paper awards, competitive "
            "fellowships or grants awarded on the basis of excellence, "
            "national honor society inductions."
        ),
    },
    {
        "key": "memberships",
        "title": "Membership in Associations Requiring Outstanding Achievement",
        "cfr_citation": "8 CFR 204.5(h)(3)(ii)",
        "description": (
            "Documentation of the alien's membership in associations in the "
            "field which require outstanding achievements of their members, "
            "as judged by recognized national or international experts."
        ),
        "evidence_examples": (
            "Senior/Fellow grade IEEE membership, selective honor societies, "
            "invitation-only professional academies, board-certified "
            "specialty colleges with competitive admission."
        ),
    },
    {
        "key": "media",
        "title": "Published Material About the Candidate in Professional or Major Media",
        "cfr_citation": "8 CFR 204.5(h)(3)(iii)",
        "description": (
            "Published material about the alien in professional or major "
            "trade publications or other major media, relating to the "
            "alien's work in the field."
        ),
        "evidence_examples": (
            "News articles, interviews, profiles in trade publications, "
            "press coverage of the candidate's work (not merely about the "
            "employer)."
        ),
    },
    {
        "key": "judging",
        "title": "Participation as a Judge of the Work of Others",
        "cfr_citation": "8 CFR 204.5(h)(3)(iv)",
        "description": (
            "Evidence of the alien's participation, either individually or "
            "on a panel, as a judge of the work of others in the same or an "
            "allied field of specification."
        ),
        "evidence_examples": (
            "Peer review for journals/conferences, grant review panels, "
            "thesis/dissertation committees, hackathon or competition "
            "judging, editorial board service."
        ),
    },
    {
        "key": "original_contributions",
        "title": "Original Contributions of Major Significance",
        "cfr_citation": "8 CFR 204.5(h)(3)(v)",
        "description": (
            "Evidence of the alien's original scientific, scholarly, "
            "artistic, athletic, or business-related contributions of major "
            "significance in the field."
        ),
        "evidence_examples": (
            "Patents that have been licensed/commercialized, widely adopted "
            "methods or tools, high citation counts, letters from independent "
            "experts describing the impact of the work."
        ),
    },
    {
        "key": "scholarly_articles",
        "title": "Authorship of Scholarly Articles",
        "cfr_citation": "8 CFR 204.5(h)(3)(vi)",
        "description": (
            "Evidence of the alien's authorship of scholarly articles in "
            "the field, in professional or major trade publications or "
            "other major media."
        ),
        "evidence_examples": (
            "Peer-reviewed journal articles, conference papers, book "
            "chapters, technical reports with an ISSN/ISBN, citation record."
        ),
    },
    {
        "key": "exhibitions",
        "title": "Display of Work at Artistic Exhibitions or Showcases",
        "cfr_citation": "8 CFR 204.5(h)(3)(vii)",
        "description": (
            "Evidence of the display of the alien's work in the field at "
            "artistic exhibitions or showcases."
        ),
        "evidence_examples": (
            "Gallery or museum exhibitions, juried art/design showcases, "
            "featured work at recognized industry showcases."
        ),
    },
    {
        "key": "leading_role",
        "title": "Leading or Critical Role for Distinguished Organizations",
        "cfr_citation": "8 CFR 204.5(h)(3)(viii)",
        "description": (
            "Evidence that the alien has performed in a leading or critical "
            "role for organizations or establishments that have a "
            "distinguished reputation."
        ),
        "evidence_examples": (
            "Principal investigator on major grants, founder/C-suite of a "
            "notable company, lead architect/engineer on flagship products, "
            "department or lab head at a recognized institution."
        ),
    },
    {
        "key": "high_salary",
        "title": "High Salary or Remuneration Relative to Others in the Field",
        "cfr_citation": "8 CFR 204.5(h)(3)(ix)",
        "description": (
            "Evidence that the alien has commanded a high salary or other "
            "significantly high remuneration for services, in relation to "
            "others in the field."
        ),
        "evidence_examples": (
            "Compensation surveys/benchmarks showing pay well above peers "
            "in the same role, geography, and experience level; equity or "
            "bonus structures reflecting exceptional value."
        ),
    },
    {
        "key": "commercial_success",
        "title": "Commercial Success in the Performing Arts",
        "cfr_citation": "8 CFR 204.5(h)(3)(x)",
        "description": (
            "Evidence of commercial successes in the performing arts, as "
            "shown by box office receipts or record, cassette, compact disc, "
            "or video sales."
        ),
        "evidence_examples": (
            "Box office revenue, streaming/sales figures, chart placements, "
            "distribution deals tied to the candidate's performances."
        ),
    },
]

EB1A_CRITERIA_BY_KEY: dict[str, dict[str, str]] = {c["key"]: c for c in EB1A_CRITERIA}


# ---------------------------------------------------------------------------
# Resume upload constraints
# ---------------------------------------------------------------------------
ALLOWED_RESUME_EXTENSIONS = {".pdf", ".doc", ".docx"}
MAX_RESUME_SIZE_MB = 25
MAX_RESUME_SIZE_BYTES = MAX_RESUME_SIZE_MB * 1024 * 1024

# Below this many extracted characters, a PDF is treated as scanned/image-only
# and routed to the Claude vision fallback instead of being accepted as-is.
MIN_EXTRACTED_TEXT_CHARS = 200

# Hard timeout (seconds) for any external document conversion (LibreOffice, etc.)
# so a malformed upload can't hang a request indefinitely.
CONVERSION_TIMEOUT_SECONDS = 30
