import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app import app
from database import Base, get_db
from auth import create_access_token
from config import Settings

# Isolated in-memory SQLite database for deterministic Phase 5 ORM/auth tests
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
def setup_test_db():
    Base.metadata.create_all(bind=test_engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


client = TestClient(app)


def test_register_login_and_profile_update():
    reg = client.post(
        "/api/auth/register",
        json={
            "fullName": "Priya Nair",
            "email": "priya@college.edu",
            "password": "StrongPassword123",
            "preferredLanguage": "kn",
        },
    )
    assert reg.status_code == 201
    reg_data = reg.json()
    assert reg_data["user"]["email"] == "priya@college.edu"
    assert reg_data["user"]["preferredLanguage"] == "kn"
    assert "password" not in reg_data["user"]
    token = reg_data["accessToken"]

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={
            "fullName": "Priya Clone",
            "email": "priya@college.edu",
            "password": "StrongPassword123",
            "preferredLanguage": "en",
        },
    )
    assert dup.status_code == 409

    # Wrong password rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "priya@college.edu", "password": "wrong"},
    )
    assert bad_login.status_code == 401

    # Valid login works
    good_login = client.post(
        "/api/auth/login",
        json={"email": "priya@college.edu", "password": "StrongPassword123"},
    )
    assert good_login.status_code == 200

    # Profile read & update
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["fullName"] == "Priya Nair"

    updated = client.patch(
        "/api/auth/profile",
        headers={"Authorization": f"Bearer {token}"},
        json={"fullName": "Priya N.", "preferredLanguage": "hi"},
    )
    assert updated.status_code == 200
    assert updated.json()["fullName"] == "Priya N."
    assert updated.json()["preferredLanguage"] == "hi"


def test_saved_conversations_and_user_isolation():
    user_a = client.post(
        "/api/auth/register",
        json={
            "fullName": "User A",
            "email": "usera@college.edu",
            "password": "Password123!",
            "preferredLanguage": "en",
        },
    ).json()
    user_b = client.post(
        "/api/auth/register",
        json={
            "fullName": "User B",
            "email": "userb@college.edu",
            "password": "Password123!",
            "preferredLanguage": "en",
        },
    ).json()

    headers_a = {"Authorization": f"Bearer {user_a['accessToken']}"}
    headers_b = {"Authorization": f"Bearer {user_b['accessToken']}"}

    # User A sends a chat message -> persisted in DB
    chat_res = client.post(
        "/api/chat",
        headers=headers_a,
        json={"message": "Tell me about B.Tech scholarships", "preferredLanguage": "en"},
    )
    assert chat_res.status_code == 200
    conv_id = chat_res.json()["conversationId"]
    assert not conv_id.startswith("guest-")

    # User A sees saved conversation and messages
    list_a = client.get("/api/conversations", headers=headers_a)
    assert list_a.status_code == 200
    assert len(list_a.json()) == 1

    detail_a = client.get(f"/api/conversations/{conv_id}", headers=headers_a)
    assert detail_a.status_code == 200
    assert len(detail_a.json()["messages"]) == 2

    # User B cannot read or delete User A's conversation
    assert client.get(f"/api/conversations/{conv_id}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/conversations/{conv_id}", headers=headers_b).status_code == 404

    # User A can delete their own conversation
    assert client.delete(f"/api/conversations/{conv_id}", headers=headers_a).status_code == 200
    assert client.get("/api/conversations", headers=headers_a).json() == []


def test_guest_chat_stays_temporary():
    guest_res = client.post(
        "/api/chat",
        json={"message": "What is the hostel fee?", "preferredLanguage": "auto"},
    )
    assert guest_res.status_code == 200
    assert guest_res.json()["conversationId"].startswith("guest-")


def test_production_environment_rejects_weak_jwt_secret():
    production = Settings(
        app_env="production",
        jwt_secret_key="dev-only",
    )
    with pytest.raises(HTTPException) as exc:
        create_access_token("test-user", production)
    assert exc.value.status_code == 500
