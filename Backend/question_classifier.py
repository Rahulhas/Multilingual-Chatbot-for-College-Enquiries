import re
from typing import Dict, Literal, Optional

QuestionCategory = Literal[
    "general",
    "college_specific",
    "follow_up",
    "comparison",
    "current",
]

FOLLOW_UP_RE = re.compile(
    r"\b(its|their|the same|that college|that university|there|it)\b|"
    r"\b(also|about that|what about|एह? also)\b",
    re.IGNORECASE,
)

COMPARISON_RE = re.compile(
    r"\b(compare|comparison|versus|\bv[s.]?\b|better|difference|which is better)\b|"
    r"(तुलना|तुलनात्मक|कौन\s+(?:सा|सी|से)\s+(?:अच्छा|बेहतर)|比)",
    re.IGNORECASE,
)

CURRENT_RE = re.compile(
    r"\b(current|latest|today|now|currently|open|deadline|notification|"
    r"admission dates?|exam dates?|cutoff|202[4-9])\b|"
    r"(हाल\s*का|नवीनतम|अभी|आज|प्रवेश\s+तिथि|अंतिम\s+तिथि)|"
    r"(ಇತ್ತೀಚಿನ|ಪ್ರಸ್ತುತ|ಈಗ|ಅಂತಿಮ\s+ದಿನಾಂಕ)",
    re.IGNORECASE,
)

KNOWN_INSTITUTIONS = (
    "Bangalore University",
    "IIT Bombay",
    "IIT Madras",
    "IIT Delhi",
    "IIT Kanpur",
    "IIT Kharagpur",
    "Delhi University",
    "University of Delhi",
    "NIT Karnataka",
    "National Institute of Technology Karnataka",
)

INSTITUTION_ALIASES = {
    "Bangalore University": ("bangalore university", "bangalore varsity", "bu"),
    "IIT Bombay": ("iit bombay", "iitb", "bombay iit"),
    "IIT Madras": ("iit madras", "iitm", "madras iit"),
    "IIT Delhi": ("iit delhi", "iitd", "delhi iit"),
    "IIT Kanpur": ("iit kanpur", "iitk", "kanpur iit"),
    "IIT Kharagpur": ("iit kharagpur", "iitkgp", "kharagpur iit"),
    "Delhi University": ("delhi university", "university of delhi", "du"),
    "NIT Karnataka": (
        "nit karnataka",
        "national institute of technology karnataka",
        "nit suratkal",
        "nitk",
    ),
    "RV College of Engineering": (
        "rv college of engineering",
        "rvce",
        "rashtreeya vidyalaya college of engineering",
    ),
    "Visvesvaraya Technological University": (
        "visvesvaraya technological university",
        "vtu",
    ),
}


def extract_institution(text: str) -> Optional[str]:
    for institution, aliases in INSTITUTION_ALIASES.items():
        if institution not in KNOWN_INSTITUTIONS:
            pass
        for alias in aliases:
            if re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", text, re.IGNORECASE):
                return institution
    for institution in KNOWN_INSTITUTIONS:
        for alias in (institution,):
            if re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", text, re.IGNORECASE):
                return institution
    return None


def extract_institutions(text: str) -> list[str]:
    found: list[str] = []
    for canonical, aliases in INSTITUTION_ALIASES.items():
        if any(
            re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", text, re.IGNORECASE)
            for alias in aliases
        ):
            found.append(canonical)

    for canonical in KNOWN_INSTITUTIONS:
        if canonical in found:
            continue
        if re.search(rf"(?<![a-z0-9]){re.escape(canonical)}(?![a-z0-9])", text, re.IGNORECASE):
            found.append(canonical)
    return found


def classify_question(
    question: str,
    history: list[Dict[str, str]] | None = None,
    previous_institution: Optional[str] = None,
) -> tuple[QuestionCategory, Optional[str], Optional[str]]:
    clean = question.strip()
    lower = clean.lower()
    institutions = extract_institutions(clean)
    institution = institutions[0] if institutions else extract_institution(clean)

    if COMPARISON_RE.search(clean) or len(institutions) >= 2:
        return "comparison", institution, "comparison"

    if institution:
        return "college_specific", institution, None

    if CURRENT_RE.search(clean):
        return "current", previous_institution, "current"

    if FOLLOW_UP_RE.search(clean) and (history or previous_institution):
        return "follow_up", previous_institution, "context"

    return "general", previous_institution, None
