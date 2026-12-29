from abc import ABC, abstractmethod
import asyncio
import logging
from datetime import datetime
from typing import Any, Dict, List, Tuple
from urllib.parse import urlparse
from config import Settings
from language import build_cross_lingual_queries
from schemas import ResolvedLanguage, SourceCategory, SourceCitation

logger = logging.getLogger(__name__)

OFFICIAL_ACADEMIC_SUFFIXES = (".edu", ".edu.in", ".ac.in", ".gov.in", ".nic.in")
OFFICIAL_EDU_DOMAINS = (
    "ugc.gov.in",
    "aicte-india.org",
    "nta.ac.in",
    "nirfindia.org",
    "education.gov.in",
    "scholarships.gov.in",
    "cbse.gov.in",
    "cbseacademic.nic.in",
    "ncert.nic.in",
    "nsp.gov.in",
)
SOCIAL_DOMAINS = (
    "x.com",
    "twitter.com",
    "instagram.com",
    "facebook.com",
    "linkedin.com",
    "youtube.com",
)


class SearchProviderError(Exception):
    """Raised when internet search fails or is unconfigured."""


def classify_source(url: str | None, settings: Settings) -> Tuple[SourceCategory, bool, int]:
    """
    Classify a search result URL and assign a reliability rank score.
    Prioritizes configured official college domains and verified academic/gov sites,
    while marking unverified social media posts clearly.
    """
    if not url:
        return "web", False, 10

    parsed = urlparse(url.lower())
    host = parsed.netloc.removeprefix("www.")
    full_lower = url.lower()

    configured_domain = settings.college_official_domain.strip().lower().removeprefix("www.")
    if configured_domain and (host == configured_domain or host.endswith(f".{configured_domain}")):
        return "official_web", True, 100

    if any(host.endswith(suffix) for suffix in OFFICIAL_ACADEMIC_SUFFIXES) or any(
        host == dom or host.endswith(f".{dom}") for dom in OFFICIAL_EDU_DOMAINS
    ):
        return "official_web", True, 85

    if any(host == dom or host.endswith(f".{dom}") for dom in SOCIAL_DOMAINS):
        handles = [
            h.strip().lower().lstrip("@")
            for h in settings.college_social_handles.split(",")
            if h.strip()
        ]
        if handles and any(handle in full_lower for handle in handles):
            return "social", True, 70
        return "social", False, 20

    return "web", False, 50


def _clean_snippet(raw_text: str | None, limit: int = 280) -> str:
    if not raw_text:
        return ""
    collapsed = " ".join(raw_text.split())
    if len(collapsed) <= limit:
        return collapsed
    return collapsed[: limit - 3].rstrip() + "..."


async def prepare_search_queries(
    question: str, detected_lang: ResolvedLanguage, settings: Settings
) -> List[str]:
    """
    Build clean search queries for every question, adding an English translation
    for Hindi/Kannada/mixed questions so official portals and regional sources are both retrieved.
    """
    queries = await build_cross_lingual_queries(
        question=question,
        detected_lang=detected_lang,
        settings=settings,
        include_college_prefix=True,
    )

    year = datetime.now().year
    broadened: List[str] = []
    for query in queries:
        clean = " ".join(query.split()).strip()
        clean_lower = clean.lower()
        if " india " not in f" {clean_lower} ":
            clean = f"{clean} India"
        if not any(token in clean_lower for token in ("official", "gov", "university", "college")):
            clean = f"official {clean}"
        broadened.append(clean)
        if detected_lang in ("hi", "kn") and " " in clean:
            broadened.append(f"{clean} {year} admission")
    return list(dict.fromkeys(broadened))[:3]


class BaseSearchProvider(ABC):
    """Provider-independent abstraction for automatic web search."""

    name: str

    @abstractmethod
    async def search(
        self,
        question: str,
        detected_lang: ResolvedLanguage = "en",
        max_results: int | None = None,
    ) -> List[SourceCitation]:
        """Search the web and return reliability-ranked SourceCitations."""


class TavilySearchProvider(BaseSearchProvider):
    name = "tavily"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def _run_tavily_sync(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        from tavily import TavilyClient

        client = TavilyClient(api_key=self.settings.tavily_api_key.strip())
        kwargs: Dict[str, Any] = {
            "query": query,
            "search_depth": self.settings.search_depth,
            "max_results": max_results,
            "include_answer": False,
        }
        response = client.search(**kwargs)
        return response.get("results", []) if isinstance(response, dict) else []

    async def search(
        self,
        question: str,
        detected_lang: ResolvedLanguage = "en",
        max_results: int | None = None,
    ) -> List[SourceCitation]:
        if not self.settings.tavily_api_key.strip():
            logger.info("TAVILY_API_KEY not configured; skipping live web search.")
            return []

        target_limit = max_results or self.settings.search_max_results
        queries = await prepare_search_queries(question, detected_lang, self.settings)

        async def search_query(query: str, per_query_limit: int) -> List[Dict[str, Any]]:
            try:
                return await asyncio.to_thread(
                    self._run_tavily_sync,
                    query,
                    per_query_limit,
                )
            except Exception as exc:
                logger.warning("Tavily search error for query '%s': %s", query, exc)
                return []

        raw_result_groups = await asyncio.gather(
            *(
                search_query(
                    query,
                    target_limit if len(queries) == 1 else max(3, target_limit - idx),
                )
                for idx, query in enumerate(queries)
            )
        )
        raw_results = [item for group in raw_result_groups for item in group]

        # Deduplicate by URL and rank official college sources first
        seen_urls = set()
        scored_citations: List[Tuple[int, SourceCitation]] = []

        for item in raw_results:
            url = item.get("url")
            if url and url in seen_urls:
                continue
            if url:
                seen_urls.add(url)

            category, verified, rank_score = classify_source(url, self.settings)
            citation = SourceCitation(
                id=f"web-{len(scored_citations) + 1}",
                title=(item.get("title") or url or "Web Result").strip(),
                url=url,
                snippet=_clean_snippet(item.get("content")),
                publishedDate=item.get("published_date") or None,
                category=category,
                verified=verified,
            )
            scored_citations.append((rank_score, citation))

        scored_citations.sort(key=lambda pair: pair[0], reverse=True)
        return [citation for _, citation in scored_citations[:target_limit]]


def get_search_provider(settings: Settings) -> BaseSearchProvider:
    provider_name = settings.search_provider.strip().lower()
    if provider_name == "tavily":
        return TavilySearchProvider(settings)
    raise SearchProviderError(f"Unsupported SEARCH_PROVIDER '{settings.search_provider}'.")
