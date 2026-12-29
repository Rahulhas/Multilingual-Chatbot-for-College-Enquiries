from pathlib import Path
from unittest.mock import AsyncMock, patch
from fpdf import FPDF
import pytest
from chatbot import ChatbotService, filter_relevant_sources
from config import Settings
from language import LanguageService
from rag import RAGService
from schemas import ChatRequest, SourceCitation


def test_detects_english_hindi_kannada_and_mixed_languages():
    svc = LanguageService()

    assert svc.detect_language_details("What is the B.Tech admission fee?") == ("en", False)
    assert svc.detect_language_details("कॉलेज की फीस कितनी है?") == ("hi", False)
    assert svc.detect_language_details("ಕಾಲೇಜು ಶುಲ್ಕ ಎಷ್ಟು?") == ("kn", False)

    # Hinglish & Kanglish mixed queries
    assert svc.detect_language_details("BTech admission kab start hoga aur fees kitni hai?") == ("hi", True)
    assert svc.detect_language_details("Hostel fees eshtu matte exam yavaga start agutte?") == ("kn", True)
    assert svc.detect_language_details("Mca admission padeyalu process yenide") == ("kn", True)
    assert svc.detect_language_details("mca ka admission process kya hai") == ("hi", True)


def test_manual_language_lock_never_overrides():
    svc = LanguageService()
    # User writes in Hindi, but manually selected Kannada
    detected, target = svc.resolve_target_language("कॉलेज प्रवेश कब शुरू होगा?", "kn")
    assert detected == "hi"
    assert target == "kn"

    # User writes in Kannada, but manually selected English
    detected2, target2 = svc.resolve_target_language("ಕಾಲೇಜು ಶುಲ್ಕ ಎಷ್ಟು?", "en")
    assert detected2 == "kn"
    assert target2 == "en"


def test_mca_question_excludes_unrelated_btech_fee_evidence():
    btech_source = SourceCitation(
        id="doc-1",
        title="Scholarships and Fee Policies",
        snippet="B.Tech / B.E. tuition ranges from INR 75,000 to INR 120,000 per year.",
        category="college_doc",
        verified=True,
    )
    mca_source = SourceCitation(
        id="web-1",
        title="Master of Computer Applications fee structure",
        snippet="The published MCA tuition is INR 90,000 per academic year.",
        url="https://college.ac.in/mca-fees",
        category="official_web",
        verified=True,
    )

    selected = filter_relevant_sources(
        "What is the average fees for an MCA?", [btech_source, mca_source]
    )

    assert selected == [mca_source]


@pytest.mark.anyio
async def test_cross_lingual_rag_retrieves_english_pdf_for_kannada_question(tmp_path: Path):
    docs_dir = tmp_path / "documents"
    chroma_dir = tmp_path / "chroma_db"
    docs_dir.mkdir()

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.multi_cell(0, 8, "Hostel fees are INR 85,000 per academic year including mess dining.")
    pdf.output(str(docs_dir / "hostel_fees.pdf"))

    settings = Settings(
        documents_dir=str(docs_dir),
        chroma_persist_dir=str(chroma_dir),
        groq_api_key="test-key",
        gemini_api_key="",
        openai_api_key="",
        embedding_provider="local",
    )
    rag = RAGService(settings)
    rag.ingest_documents()

    with patch(
        "language.generate_with_failover",
        AsyncMock(return_value=("hostel fees per year", "groq")),
    ):
        results = await rag.retrieve("ಹಾಸ್ಟೆಲ್ ಶುಲ್ಕ ಎಷ್ಟು?", detected_lang="kn", top_k=2)

    assert len(results) >= 1
    assert "85,000" in (results[0].snippet or "")


@pytest.mark.anyio
async def test_chatbot_honors_manual_language_in_system_prompt():
    settings = Settings(groq_api_key="test-key", tavily_api_key="")
    service = ChatbotService(settings)

    captured_messages = []

    async def fake_generate(_settings, messages):
        captured_messages.extend(messages)
        return "ಕನ್ನಡದಲ್ಲಿ ಉತ್ತರ", "groq"

    with (
        patch.object(service.rag_service, "retrieve", AsyncMock(return_value=[])),
        patch.object(service.search_provider, "search", AsyncMock(return_value=[])),
        patch("chatbot.generate_with_failover", side_effect=fake_generate),
    ):
        res = await service.process_message(
            ChatRequest(message="College admission kab hoga?", preferredLanguage="kn")
        )

    assert res.detectedLanguage == "hi"
    assert res.language == "kn"
    assert "Kannada" in captured_messages[0]["content"]


@pytest.mark.anyio
async def test_chatbot_keeps_missing_program_evidence_out_of_context():
    settings = Settings(groq_api_key="test-key", tavily_api_key="")
    service = ChatbotService(settings)
    btech_source = SourceCitation(
        id="doc-1",
        title="Scholarships and Fee Policies",
        snippet="B.Tech / B.E. tuition ranges from INR 75,000 to INR 120,000 per year.",
        category="college_doc",
        verified=True,
    )
    captured_messages = []

    async def fake_generate(_settings, messages):
        captured_messages.extend(messages)
        return "MCA fee information is unavailable.", "groq"

    with (
        patch.object(service.rag_service, "retrieve", AsyncMock(return_value=[btech_source])),
        patch.object(service.search_provider, "search", AsyncMock(return_value=[])),
        patch("chatbot.generate_with_failover", side_effect=fake_generate),
    ):
        response = await service.process_message(
            ChatRequest(message="What is the average fees for an MCA?", preferredLanguage="en")
        )

    assert response.sources == []
    assert "75,000" not in captured_messages[0]["content"]
    assert "online verification is unavailable" in captured_messages[0]["content"]
    assert "ask one concise clarifying question" in captured_messages[0]["content"]
    assert "Related FAQs" in captured_messages[0]["content"]
