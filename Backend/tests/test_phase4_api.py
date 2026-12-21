from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["aiProvider"] in {"groq", "openai", "gemini"}
    assert data["phaseReady"]["phase4_fastapi"] is True


def test_chat_endpoint_english_and_manual_language():
    response = client.post(
        "/api/chat",
        json={"message": "What are the engineering admission dates?", "preferredLanguage": "en"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["language"] == "en"
    assert data["detectedLanguage"] == "en"
    assert data["conversationId"].startswith("guest-")
    assert isinstance(data["sources"], list)


def test_chat_endpoint_hindi_and_kannada_detection():
    hi_res = client.post(
        "/api/chat",
        json={"message": "कॉलेज प्रवेश प्रक्रिया क्या है?", "preferredLanguage": "auto"},
    )
    assert hi_res.status_code == 200
    assert hi_res.json()["detectedLanguage"] == "hi"
    assert hi_res.json()["language"] == "hi"

    kn_res = client.post(
        "/api/chat",
        json={"message": "ಕಾಲೇಜು ಪ್ರವೇಶ ಪ್ರಕ್ರಿಯೆ ಹೇಗಿದೆ?", "preferredLanguage": "auto"},
    )
    assert kn_res.status_code == 200
    assert kn_res.json()["detectedLanguage"] == "kn"
    assert kn_res.json()["language"] == "kn"


def test_chat_validation_rejects_empty_message():
    response = client.post(
        "/api/chat",
        json={"message": "", "preferredLanguage": "auto"},
    )
    assert response.status_code == 422


def test_guest_blocked_from_saved_conversations():
    response = client.get("/api/conversations")
    assert response.status_code == 401
