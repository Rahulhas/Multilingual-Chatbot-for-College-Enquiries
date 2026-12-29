import asyncio
from unittest.mock import AsyncMock, patch
import pytest
from chatbot import ChatbotService, should_search_web
from schemas import SourceCitation
from config import Settings
from schemas import ChatRequest
from web_search import TavilySearchProvider, classify_source, prepare_search_queries


def make_settings(**overrides) -> Settings:
    defaults = {
        "search_provider": "tavily",
        "search_depth": "basic",
        "search_max_results": 5,
        "tavily_api_key": "tvly-test-key",
        "college_name": "",
        "college_official_domain": "",
        "college_social_handles": "",
        "groq_api_key": "",
        "openai_api_key": "",
        "gemini_api_key": "",
    }
    defaults.update(overrides)
    return Settings(**defaults)


def test_classify_source_prioritizes_official_over_unverified_social():
    s = make_settings(
        college_official_domain="rvce.edu.in",
        college_social_handles="@RVCE_Official",
    )

    assert classify_source("https://www.rvce.edu.in/admissions", s) == ("official_web", True, 100)
    assert classify_source("https://www.ugc.gov.in/notices", s) == ("official_web", True, 85)
    assert classify_source("https://x.com/RVCE_Official/status/123", s) == ("social", True, 70)
    assert classify_source("https://x.com/random_student/status/999", s) == ("social", False, 20)
    assert classify_source("https://indianexpress.com/article/edu", s) == ("web", False, 50)


@pytest.mark.anyio
async def test_tavily_search_ranks_and_deduplicates_results():
    s = make_settings(college_official_domain="vtu.ac.in")
    provider = TavilySearchProvider(s)

    fake_results = [
        {
            "title": "Random Tweet",
            "url": "https://x.com/someone/status/1",
            "content": "Unverified rumor about exam dates.",
            "published_date": "2026-11-20",
        },
        {
            "title": "VTU Exam Circular",
            "url": "https://vtu.ac.in/en/exam-circular",
            "content": "Official circular announcing semester examination dates.",
            "published_date": "2026-11-22",
        },
        {
            "title": "Duplicate VTU",
            "url": "https://vtu.ac.in/en/exam-circular",
            "content": "Duplicate entry should be ignored.",
        },
    ]

    with patch.object(provider, "_run_tavily_sync", return_value=fake_results) as mock_sync:
        citations = await provider.search("VTU exam timetable", detected_lang="en")

    assert mock_sync.called
    assert len(citations) == 2
    assert citations[0].category == "official_web"
    assert citations[0].verified is True
    assert citations[0].publishedDate == "2026-11-22"
    assert citations[1].category == "social"
    assert citations[1].verified is False


@pytest.mark.anyio
async def test_non_english_query_prepares_english_search_query():
    s = make_settings(groq_api_key="test-key")
    with patch("language.generate_with_failover", AsyncMock(return_value=("college admission fee scholarship", "groq"))):
        queries = await prepare_search_queries("ಕಾಲೇಜು ಪ್ರವೇಶ ಶುಲ್ಕ ಎಷ್ಟು?", "kn", s)

    assert 1 <= len(queries) <= 3
    assert any("college admission fee scholarship" in query.lower() for query in queries)
    assert any("india" in query.lower() for query in queries)
    assert any("ಕಾಲೇಜು" in query for query in queries)


@pytest.mark.anyio
async def test_chatbot_always_triggers_search_and_rag_together():
    s = make_settings(groq_api_key="test-key")
    service = ChatbotService(s)
    rag_started = asyncio.Event()
    search_started = asyncio.Event()

    async def retrieve(*_args, **_kwargs):
        rag_started.set()
        await asyncio.wait_for(search_started.wait(), timeout=0.5)
        return []

    async def search(*_args, **_kwargs):
        search_started.set()
        await asyncio.wait_for(rag_started.wait(), timeout=0.5)
        return []

    with (
        patch.object(service.rag_service, "retrieve", AsyncMock(side_effect=retrieve)) as mock_rag,
        patch.object(service.search_provider, "search", AsyncMock(side_effect=search)) as mock_search,
        patch("chatbot.generate_with_failover", AsyncMock(return_value=("Grounded reply", "groq"))),
    ):
        res = await service.process_message(
            ChatRequest(message="What is the hostel fee?", preferredLanguage="en")
        )

    assert res.reply == "Grounded reply"
    mock_rag.assert_awaited_once()
    mock_search.assert_awaited_once()


@pytest.mark.anyio
async def test_named_college_retries_with_broader_query_when_initial_search_is_empty():
    service = ChatbotService(make_settings())
    online_result = SourceCitation(
        id="web-1",
        title="KLE Technological University courses",
        url="https://example.edu/kle-courses",
        snippet="KLE offers undergraduate engineering courses.",
        category="web",
        verified=False,
    )

    with (
        patch.object(service.rag_service, "retrieve", AsyncMock(return_value=[])),
        patch.object(
            service.search_provider,
            "search",
            AsyncMock(side_effect=[[], [online_result]]),
        ) as mock_search,
        patch(
            "chatbot.generate_with_failover",
            AsyncMock(return_value=("KLE offers undergraduate engineering courses.", "groq")),
        ),
    ):
        response = await service.process_message(
            ChatRequest(
                message="What undergraduate courses does KLE Technological University offer?",
                preferredLanguage="en",
            )
        )

    assert response.sources == [online_result]
    assert mock_search.await_count == 2
    assert "official courses admissions fees contact" in mock_search.await_args_list[1].args[0]


@pytest.mark.anyio
async def test_named_college_question_fetches_and_cites_official_site_pages():
    service = ChatbotService(make_settings())
    official_result = SourceCitation(
        id="web-1",
        title="KLE Technological University",
        url="https://www.kletech.ac.in/admissions",
        snippet="Official university admissions information.",
        category="official_web",
        verified=True,
    )
    official_page = {
        "source_url": "https://www.kletech.ac.in/mca",
        "title": "MCA fee and admission information",
        "text": "The official MCA tuition information is available here.",
    }

    with (
        patch.object(service.rag_service, "retrieve", AsyncMock(return_value=[])),
        patch.object(service.search_provider, "search", AsyncMock(return_value=[official_result])),
        patch.object(
            service.college_collector,
            "collect",
            AsyncMock(return_value=[official_page]),
        ) as mock_collect,
        patch("chatbot.generate_with_failover", AsyncMock(return_value=("Official fee details [1].", "groq"))),
    ):
        response = await service.process_message(
            ChatRequest(
                message="What is the MCA fee at KLE Technological University Hubli?",
                preferredLanguage="en",
            )
        )

    assert response.category == "college_specific"
    assert response.institution == "KLE Technological University"
    assert any(source.url == official_page["source_url"] for source in response.sources)
    mock_collect.assert_awaited_once_with(
        "KLE Technological University",
        "https://www.kletech.ac.in/admissions",
    )


@pytest.mark.anyio
async def test_named_college_without_live_search_does_not_claim_to_have_checked_sources():
    service = ChatbotService(make_settings(tavily_api_key=""))

    with (
        patch.object(service.rag_service, "retrieve", AsyncMock(return_value=[])),
        patch.object(service.search_provider, "search", AsyncMock(return_value=[])),
        patch(
            "chatbot.generate_with_failover",
            AsyncMock(return_value=("The fee was not found.", "groq")),
        ),
    ):
        response = await service.process_message(
            ChatRequest(
                message="What is the MCA fee at KLE Technological University?",
                preferredLanguage="en",
            )
        )

    assert response.institution == "KLE Technological University"
    assert response.sources == []
    assert "live web search is not configured" in response.reply


@pytest.mark.anyio
async def test_tavily_queries_run_concurrently():
    provider = TavilySearchProvider(make_settings())
    queries_started = asyncio.Event()
    query_count = 0
    timed_out = 0

    async def fake_to_thread(*_args, **_kwargs):
        nonlocal query_count, timed_out
        query_count += 1
        if query_count == 3:
            queries_started.set()
        try:
            await asyncio.wait_for(queries_started.wait(), timeout=0.5)
        except asyncio.TimeoutError:
            timed_out += 1
        return []

    with (
        patch("web_search.prepare_search_queries", AsyncMock(return_value=["q1", "q2", "q3"])),
        patch("web_search.asyncio.to_thread", side_effect=fake_to_thread),
    ):
        results = await provider.search("question", detected_lang="en")

    assert results == []
    assert query_count == 3
    assert timed_out == 0


def test_search_decision_is_category_and_evidence_aware():
    assert should_search_web("general", []) is True
    assert should_search_web("college_specific", []) is True
    assert should_search_web("comparison", []) is True
    assert should_search_web("current", []) is True
    assert should_search_web(
        "follow_up",
        [
            SourceCitation(id="1", title="Hostel policy", category="college_doc", verified=True),
            SourceCitation(id="2", title="Fee document", category="college_doc", verified=True),
        ],
    ) is False
