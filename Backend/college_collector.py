import asyncio
import hashlib
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx

from config import Settings
from schemas import SourceCitation
from web_search import BaseSearchProvider


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []
        self.links: list[str] = []
        self._in_title = False
        self._in_ignored = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "title":
            self._in_title = True
        if tag in ("script", "style", "nav", "header", "footer"):
            self._in_ignored = True
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        if tag in ("script", "style", "nav", "header", "footer"):
            self._in_ignored = False

    def handle_data(self, data: str) -> None:
        clean = " ".join(data.split())
        if not clean:
            return
        if self._in_title:
            self.title_parts.append(clean)
        if not self._in_ignored:
            self.text_parts.append(clean)


def slugify_college(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "general"


class CollegeWebsiteCollector:
    def __init__(
        self,
        settings: Settings,
        search_provider: BaseSearchProvider,
        max_pages: int = 10,
        timeout: float = 12.0,
    ) -> None:
        self.settings = settings
        self.search_provider = search_provider
        self.max_pages = max_pages
        self.timeout = timeout

    async def discover_official_site(
        self,
        institution: str,
        detected_lang: str = "en",
        search_results: list[SourceCitation] | None = None,
    ) -> str | None:
        configured = self.settings.college_official_domain.strip().removeprefix("www.")
        if configured:
            return f"https://{configured}"

        results = search_results
        if results is None:
            results = await self.search_provider.search(
                f"{institution} official website admissions courses fees",
                detected_lang=detected_lang,  # type: ignore[arg-type]
                max_results=10,
            )
        institution_words = {
            re.sub(r"[^a-z0-9]", "", word)
            for word in institution.lower().split()
            if len(word) >= 3
            and word.lower()
            not in {"university", "college", "institute", "school", "technological", "technology"}
        }
        candidates: list[tuple[int, str]] = []
        for result in results:
            if not result.url or not result.verified:
                continue
            host = urlparse(result.url).netloc.lower().removeprefix("www.")
            haystack = f"{host} {result.title.lower()}"
            score = sum(1 for word in institution_words if word in haystack)
            if score:
                candidates.append((score, result.url))

        if candidates:
            candidates.sort(reverse=True)
            return candidates[0][1]
        return None

    def _robots_allow(self, base_url: str) -> RobotFileParser:
        parsed = urlparse(base_url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        robots = RobotFileParser(robots_url)
        try:
            robots.read()
        except Exception:
            robots = RobotFileParser()
        return robots

    async def collect(
        self,
        institution: str,
        start_url: str,
    ) -> list[dict]:
        robots = await asyncio.to_thread(self._robots_allow, start_url)
        base_host = urlparse(start_url).netloc.lower()
        queue = [start_url]
        visited: set[str] = set()
        documents: list[dict] = []

        async with httpx.AsyncClient(
            follow_redirects=True,
            timeout=self.timeout,
            headers={"User-Agent": "CampusAI/1.0 (educational college enquiry crawler)"},
        ) as client:
            while queue and len(documents) < self.max_pages:
                url = queue.pop(0)
                if url in visited:
                    continue
                visited.add(url)
                if not robots.can_fetch("CampusAI", url):
                    continue
                if urlparse(url).netloc.lower() != base_host:
                    continue

                try:
                    response = await client.get(url)
                    response.raise_for_status()
                except Exception:
                    continue

                content_type = response.headers.get("content-type", "").lower()
                if "text/html" not in content_type:
                    continue

                extractor = _TextExtractor()
                try:
                    extractor.feed(response.text)
                except Exception:
                    continue

                text = "\n".join(extractor.text_parts)
                text = re.sub(r"\n{3,}", "\n\n", " ".join(text.split()))
                if len(text) < 80:
                    continue

                title = " ".join(extractor.title_parts).strip() or institution
                documents.append(
                    {
                        "college": institution,
                        "college_id": slugify_college(institution),
                        "source_url": str(response.url),
                        "title": title,
                        "text": text[:12000],
                        "collected_at": datetime.now(timezone.utc).isoformat(),
                        "content_hash": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                    }
                )

                for link in extractor.links:
                    absolute = urljoin(str(response.url), link)
                    absolute_parts = urlparse(absolute)
                    if absolute_parts.scheme not in ("http", "https"):
                        continue
                    if absolute_parts.netloc.lower() != base_host:
                        continue
                    if absolute in visited or absolute in queue:
                        continue
                    queue.append(absolute)

        return documents
