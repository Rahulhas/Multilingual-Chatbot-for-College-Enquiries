import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import app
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
def setup_test_db():
    Base.metadata.create_all(bind=test_engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


client = TestClient(app)


def register_user(
    full_name: str,
    email: str,
    preferred_language: str = "auto",
    password: str = "safe-password-123",
):
    response = client.post(
        "/api/auth/register",
        json={
            "fullName": full_name,
            "email": email,
            "password": password,
            "preferredLanguage": preferred_language,
        },
    )
    return response, response.json().get("accessToken")


def test_local_registration_login_and_profile_update():
    reg, token = register_user("Priya Nair", "priya@college.edu", "kn")
    assert reg.status_code == 201
    assert reg.json()["user"]["email"] == "priya@college.edu"
    assert reg.json()["user"]["preferredLanguage"] == "kn"
    assert token

    duplicate = client.post(
        "/api/auth/register",
        json={
            "fullName": "Another User",
            "email": "priya@college.edu",
            "password": "another-password",
            "preferredLanguage": "en",
        },
    )
    assert duplicate.status_code == 409

    login = client.post(
        "/api/auth/login",
        json={"email": "PRIYA@college.edu", "password": "safe-password-123"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["id"] == reg.json()["user"]["id"]
    assert login.json()["refreshToken"]

    headers = {"Authorization": f"Bearer {token}"}
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["fullName"] == "Priya Nair"

    updated = client.patch(
        "/api/auth/profile",
        headers=headers,
        json={"fullName": "Priya N.", "preferredLanguage": "hi"},
    )
    assert updated.status_code == 200
    assert updated.json()["fullName"] == "Priya N."
    assert updated.json()["preferredLanguage"] == "hi"


def test_login_rejects_incorrect_password():
    register_user("Aarav Sharma", "aarav@college.edu")
    response = client.post(
        "/api/auth/login",
        json={"email": "aarav@college.edu", "password": "incorrect-password"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password."


def test_local_refresh_token_rotates_access_session_and_rejects_access_token():
    registration, access_token = register_user("Desktop User", "desktop@college.edu")
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={"email": "desktop@college.edu", "password": "safe-password-123"},
    )
    assert login.status_code == 200
    refresh = client.post(
        "/api/auth/refresh",
        json={"refreshToken": login.json()["refreshToken"]},
    )
    assert refresh.status_code == 200
    assert refresh.json()["user"]["id"] == registration.json()["user"]["id"]

    me = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {refresh.json()['accessToken']}"},
    )
    assert me.status_code == 200

    wrong_token_type = client.post(
        "/api/auth/refresh",
        json={"refreshToken": access_token},
    )
    assert wrong_token_type.status_code == 401


def test_invalid_bearer_token_is_rejected():
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer not.a.valid.jwt"},
    )
    assert response.status_code == 401


def test_saved_conversations_and_user_isolation():
    user_a, token_a = register_user("User A", "usera@college.edu", "en")
    user_b, token_b = register_user("User B", "userb@college.edu", "en")
    assert user_a.status_code == 201
    assert user_b.status_code == 201

    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    chat_res = client.post(
        "/api/chat",
        headers=headers_a,
        json={"message": "Tell me about B.Tech scholarships", "preferredLanguage": "en"},
    )
    assert chat_res.status_code == 200
    conv_id = chat_res.json()["conversationId"]
    assert not conv_id.startswith("guest-")

    list_a = client.get("/api/conversations", headers=headers_a)
    assert list_a.status_code == 200
    assert len(list_a.json()) == 1

    detail_a = client.get(f"/api/conversations/{conv_id}", headers=headers_a)
    assert detail_a.status_code == 200
    assert len(detail_a.json()["messages"]) == 2

    assert client.get(f"/api/conversations/{conv_id}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/conversations/{conv_id}", headers=headers_b).status_code == 404

    assert client.delete(f"/api/conversations/{conv_id}", headers=headers_a).status_code == 200
    assert client.get("/api/conversations", headers=headers_a).json() == []


def test_guest_chat_stays_temporary():
    guest_res = client.post(
        "/api/chat",
        json={"message": "What is the hostel fee?", "preferredLanguage": "auto"},
    )
    assert guest_res.status_code == 200
    assert guest_res.json()["conversationId"].startswith("guest-")
