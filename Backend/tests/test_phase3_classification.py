import pytest
from unittest.mock import AsyncMock, patch

from chatbot import ChatbotService
from chatbot import build_suggested_faqs
from config import Settings
from question_classifier import classify_question
from schemas import ChatRequest


def test_general_enquiry_is_classified_without_college():
    category, institution, reason = classify_question(
        "What is the MCA fees for taking admission?"
    )
    assert category == "general"
    assert institution is None
    assert reason is None


def test_college_specific_enquiry_identifies_known_institution():
    category, institution, _ = classify_question(
        "What is the MCA fee at Bangalore University?"
    )
    assert category == "college_specific"
    assert institution == "Bangalore University"


def test_college_specific_enquiry_identifies_unlisted_institution():
    category, institution, _ = classify_question(
        "What is the MCA fee at North Valley Institute?"
    )
    assert category == "college_specific"
    assert institution == "North Valley Institute"


def test_college_specific_enquiry_identifies_kle_technological_university():
    category, institution, _ = classify_question(
        "what is the mca fees of KLE TECHNOLOGICAL UNIVERSITY Hubli?"
    )
    assert category == "college_specific"
    assert institution == "KLE Technological University"


def test_comparison_and_current_categories():
    assert classify_question("Compare MCA fees at government and private colleges")[0] == "comparison"
    assert classify_question("Is MCA admission currently open?")[0] == "current"


def test_common_aliases_and_multi_college_comparison():
    assert classify_question("What is the hostel fee at IITB?")[1] == "IIT Bombay"
    assert classify_question("What is the fee at RVCE?")[1] == "RV College of Engineering"
    category, institution, reason = classify_question(
        "Compare Bangalore University and IIT Bombay"
    )
    assert category == "comparison"
    assert institution in ("Bangalore University", "IIT Bombay")
    assert reason == "comparison"


def test_follow_up_uses_previous_institution_context():
    category, institution, reason = classify_question(
        "What about its hostel fee?",
        history=[{"role": "user", "content": "What is the fee at IIT Bombay?"}],
        previous_institution="IIT Bombay",
    )
    assert category == "follow_up"
    assert institution == "IIT Bombay"
    assert reason == "context"


@pytest.mark.anyio
async def test_chat_response_exposes_classification_and_guest_context():
    service = ChatbotService(Settings(groq_api_key="test-key"))

    with (
        patch.object(service.rag_service, "retrieve", AsyncMock(return_value=[])),
        patch.object(service.search_provider, "search", AsyncMock(return_value=[])),
        patch("chatbot.generate_with_failover", AsyncMock(return_value=("Use this fee information.", "groq"))),
    ):
        first = await service.process_message(
            ChatRequest(message="What courses are available at Delhi University?", preferredLanguage="en")
        )
        follow_up = await service.process_message(
            ChatRequest(
                message="What about its hostel fee?",
                conversationId=first.conversationId,
                preferredLanguage="en",
            )
        )

    assert first.category == "college_specific"
    assert first.institution == "Delhi University"
    assert follow_up.category == "follow_up"
    assert follow_up.institution == "Delhi University"


def test_dynamic_multilingual_faq_generation():
    en = build_suggested_faqs("What is the MCA fee?", "general", None, "en")
    hi = build_suggested_faqs("एमसीए की फीस कितनी है?", "general", None, "hi")
    kn = build_suggested_faqs("MCA ಶುಲ್ಕ ಎಷ್ಟು?", "general", None, "kn")

    assert len(en) == 4
    assert len(set(en)) == 4
    assert any("MCA" in faq for faq in en)
    assert all(isinstance(faq, str) and faq for faq in hi)
    assert all(isinstance(faq, str) and faq for faq in kn)
