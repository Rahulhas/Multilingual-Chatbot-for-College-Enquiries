import re
from typing import List, Tuple
from ai_service import AIProviderError, generate_with_failover
from config import Settings
from schemas import LanguageCode, ResolvedLanguage

DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
KANNADA_RE = re.compile(r"[\u0C80-\u0CFF]")

HINGLISH_WORDS = {
    "kya",
    "hai",
    "hain",
    "kaise",
    "kitna",
    "kitni",
    "kitne",
    "kab",
    "kaha",
    "kahan",
    "chahiye",
    "milega",
    "milegi",
    "batao",
    "bataiye",
    "bataye",
    "mein",
    "liye",
    "hoga",
    "hogi",
    "karna",
    "karein",
    "pata",
    "kaun",
    "kaunsi",
    "jankari",
    "jaankari",
}

KANGLISH_WORDS = {
    "yavaga",
    "yaavaga",
    "eshtu",
    "yeshtu",
    "hege",
    "hegide",
    "yenu",
    "enu",
    "yenide",
    "beku",
    "padeyalu",
    "illa",
    "kodi",
    "helu",
    "heli",
    "bagge",
    "namma",
    "aagutte",
    "agutte",
    "sigutte",
    "sigutta",
    "maadu",
    "madbeku",
    "ideya",
    "yelli",
    "elli",
}


class LanguageService:
    """Handles English, Hindi, Kannada, and mixed-language (Hinglish/Kanglish) detection."""

    LANGUAGE_NAMES = {
        "en": "English",
        "hi": "Hindi",
        "kn": "Kannada",
    }

    @staticmethod
    def _tokenize_latin(text: str) -> List[str]:
        return re.findall(r"[a-zA-Z]+", text.lower())

    def detect_language_details(self, text: str) -> Tuple[ResolvedLanguage, bool]:
        """
        Return (detected_language, is_mixed_latin).
        Prioritizes Devanagari/Kannada scripts, then Hinglish/Kanglish lexical cues,
        then langdetect fallback.
        """
        has_devanagari = bool(DEVANAGARI_RE.search(text))
        has_kannada = bool(KANNADA_RE.search(text))
        tokens = set(self._tokenize_latin(text))

        if has_kannada:
            return "kn", bool(tokens)
        if has_devanagari:
            return "hi", bool(tokens)

        hi_hits = len(tokens & HINGLISH_WORDS)
        kn_hits = len(tokens & KANGLISH_WORDS)

        if kn_hits > hi_hits and kn_hits >= 1:
            return "kn", True
        if hi_hits > kn_hits and hi_hits >= 1:
            return "hi", True

        try:
            from langdetect import detect

            code = detect(text)
            if code in ("hi", "mr", "ne"):
                return "hi", False
            if code == "kn":
                return "kn", False
        except Exception:
            pass

        return "en", False

    def detect_language(self, text: str) -> ResolvedLanguage:
        detected, _ = self.detect_language_details(text)
        return detected

    def resolve_target_language(
        self, text: str, preferred_language: LanguageCode
    ) -> Tuple[ResolvedLanguage, ResolvedLanguage]:
        """
        Return (detected_language, target_reply_language).
        Manual selection stays locked even when user types in another language.
        """
        detected, _ = self.detect_language_details(text)
        if preferred_language in ("en", "hi", "kn"):
            return detected, preferred_language
        return detected, detected


async def build_cross_lingual_queries(
    question: str,
    detected_lang: ResolvedLanguage,
    settings: Settings,
    include_college_prefix: bool = False,
) -> List[str]:
    """
    Build search/retrieval queries. For Hindi/Kannada/mixed queries, also produce
    a concise English keyword query so English college documents and portals match accurately.
    """
    base_query = question.strip()
    if include_college_prefix and settings.college_name.strip():
        prefix = settings.college_name.strip()
        if prefix.lower() not in base_query.lower():
            base_query = f"{prefix} {base_query}"

    queries = [base_query]
    if detected_lang in ("hi", "kn"):
        try:
            prompt_messages = [
                {
                    "role": "system",
                    "content": (
                        "Translate the user's college enquiry into a concise English search query "
                        "(max 12 words, keywords only, no quotes or explanation)."
                    ),
                },
                {"role": "user", "content": base_query},
            ]
            english_query, _ = await generate_with_failover(settings, prompt_messages)
            cleaned_en = " ".join(english_query.strip().splitlines()).strip(' "\'')
            if cleaned_en and cleaned_en.lower() != base_query.lower():
                queries.insert(0, cleaned_en)
        except AIProviderError:
            pass

    return queries
