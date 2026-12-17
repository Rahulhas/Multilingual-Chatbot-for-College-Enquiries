from pathlib import Path
from unittest.mock import AsyncMock, patch
from fpdf import FPDF
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app import app
from config import Settings, get_settings
from database import Base, get_db

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def isolated_db():
    Base.metadata.create_all(bind=test_engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


client = TestClient(app)


def test_no_admin_routes_or_admin_schemas_exist():
    route_paths = [getattr(route, "path", "") for route in app.routes]
    assert not any("admin" in path.lower() for path in route_paths)


def test_security_rejects_tampered_jwt_and_oversized_input():
    res = client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert res.status_code == 401

    oversized = client.post(
        "/api/chat",
        json={"message": "a" * 4005, "preferredLanguage": "en"},
    )
    assert oversized.status_code == 422


def test_end_to_end_rag_search_multilingual_persistence_flow(tmp_path: Path):
    docs_dir = tmp_path / "documents"
    chroma_dir = tmp_path / "chroma_db"
    docs_dir.mkdir()

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.multi_cell(
        0,
        8,
        "Undergraduate B.Tech tuition scholarships offer 50 percent fee waiver for top rank holders.",
    )
    pdf.output(str(docs_dir / "scholarship_policy.pdf"))

    custom_settings = Settings(
        documents_dir=str(docs_dir),
        chroma_persist_dir=str(chroma_dir),
        groq_api_key="gsk-test-key",
        gemini_api_key="",
        openai_api_key="",
        embedding_provider="local",
        tavily_api_key="tvly-test-key",
        jwt_secret_key="test-secret-for-integration-32-bytes-minimum",
    )

    from rag import RAGService

    RAGService(custom_settings).ingest_documents()
    app.dependency_overrides[get_settings] = lambda: custom_settings

    # Register user
    reg = client.post(
        "/api/auth/register",
        json={
            "fullName": "Kiran Rao",
            "email": "kiran@college.edu",
            "password": "SecurePassword123",
            "preferredLanguage": "kn",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["accessToken"]
    headers = {"Authorization": f"Bearer {token}"}

    fake_tavily_results = [
        {
            "title": "Karnataka State Scholarship Portal",
            "url": "https://ssp.karnataka.gov.in/",
            "content": "Post-matric scholarship applications are open for eligible students.",
            "published_date": "2026-11-15",
        }
    ]

    with (
        patch("web_search.TavilySearchProvider._run_tavily_sync", return_value=fake_tavily_results),
        patch(
            "chatbot.generate_with_failover",
            AsyncMock(return_value=("ವಿದ್ಯಾರ್ಥಿವೇತನ ಮಾಹಿತಿ [1] [2].", "groq")),
        ),
        patch(
            "language.generate_with_failover",
            AsyncMock(return_value=("BTech scholarship fee waiver", "groq")),
        ),
    ):
        chat_res = client.post(
            "/api/chat",
            headers=headers,
            json={"message": "ವಿದ್ಯಾರ್ಥಿವೇತನ ಮಾಹಿತಿ ನೀಡಿ", "preferredLanguage": "kn"},
        )

    assert chat_res.status_code == 200
    body = chat_res.json()
    assert body["language"] == "kn"
    assert any(src["category"] == "college_doc" for src in body["sources"])
    assert any(src["category"] == "official_web" for src in body["sources"])

    # Verify saved conversation and citations persist
    conv_id = body["conversationId"]
    detail = client.get(f"/api/conversations/{conv_id}", headers=headers)
    assert detail.status_code == 200
    assert len(detail.json()["messages"]) == 2
    assert len(detail.json()["messages"][1]["sources"]) >= 2


def test_graceful_handling_when_tavily_errors(tmp_path: Path):
    custom_settings = Settings(
        documents_dir=str(tmp_path / "docs"),
        chroma_persist_dir=str(tmp_path / "chroma"),
        groq_api_key="gsk-test-key",
        gemini_api_key="",
        openai_api_key="",
        embedding_provider="local",
        tavily_api_key="tvly-test-key",
    )
    app.dependency_overrides[get_settings] = lambda: custom_settings

    with (
        patch("web_search.TavilySearchProvider._run_tavily_sync", side_effect=RuntimeError("network error")),
        patch("chatbot.generate_with_failover", AsyncMock(return_value=("Fallback safe answer", "groq"))),
    ):
        res = client.post(
            "/api/chat",
            json={"message": "What is the admission deadline?", "preferredLanguage": "en"},
        )

    assert res.status_code == 200
    assert res.json()["reply"] == "Fallback safe answer"
