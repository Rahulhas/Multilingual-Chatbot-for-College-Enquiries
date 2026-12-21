import pytest
from unittest.mock import AsyncMock, patch

from college_collector import CollegeWebsiteCollector, slugify_college
from config import Settings
from schemas import SourceCitation
from web_search import TavilySearchProvider


def test_college_slug_and_configured_official_domain():
    settings = Settings(
        college_official_domain="www.iitb.ac.in",
        tavily_api_key="",
    )
    collector = CollegeWebsiteCollector(settings, TavilySearchProvider(settings))
    assert slugify_college("IIT Bombay") == "iit-bombay"


@pytest.mark.anyio
async def test_official_site_discovery_uses_verified_search_result():
    settings = Settings(tavily_api_key="tvly-test")
    provider = TavilySearchProvider(settings)
    provider.search = AsyncMock(
        return_value=[
            SourceCitation(
                id="1",
                title="IIT Bombay - Official Website",
                url="https://www.iitb.ac.in/",
                category="official_web",
                verified=True,
            ),
            SourceCitation(
                id="2",
                title="IIT Bombay rankings",
                url="https://www.example.com/rankings",
                category="web",
                verified=False,
            ),
        ]
    )
    collector = CollegeWebsiteCollector(settings, provider)

    url = await collector.discover_official_site("IIT Bombay")

    assert url == "https://www.iitb.ac.in/"
