"""Authentication, session and profile tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import api_error, csrf_headers, register


def test_protected_route_requires_authentication(client: TestClient) -> None:
    """The Dashboard rejects a request without a valid session."""

    response = client.get("/api/v1/dashboard")

    assert response.status_code == 401
    assert api_error(response)["code"] == "authentication_required"
    assert api_error(response)["request_id"]


def test_csrf_cookie_and_header_are_required(client: TestClient) -> None:
    """An unsafe request without the double-submit token fails."""

    register(client)
    response = client.post("/api/v1/topics", json={"name": "No token"})

    assert response.status_code == 403
    assert api_error(response)["code"] == "csrf_failed"

    csrf = client.get("/api/v1/auth/csrf")
    assert csrf.status_code == 200
    assert csrf.json()["csrf_token"]


def test_register_login_logout_and_profile_update(client: TestClient) -> None:
    """A learner can open a session, update the profile and sign out."""

    user = register(client, display_name="Grace")
    assert user["email"] == "learner@example.com"
    assert client.cookies.get("atlas_session")
    assert client.cookies.get("atlas_csrf")

    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["display_name"] == "Grace"

    duplicate = client.post(
        "/api/v1/auth/register",
        json={
            "email": "learner@example.com",
            "password": "atlaspass123",
            "display_name": "Other",
        },
    )
    assert duplicate.status_code == 409
    assert api_error(duplicate)["code"] == "email_in_use"

    update = client.patch(
        "/api/v1/users/me",
        json={"timezone": "Asia/Tokyo", "daily_goal_minutes": 45},
        headers=csrf_headers(client),
    )
    assert update.status_code == 200
    assert update.json()["timezone"] == "Asia/Tokyo"
    assert update.json()["daily_goal_minutes"] == 45

    missing_csrf = client.post("/api/v1/auth/logout")
    assert missing_csrf.status_code == 403
    assert api_error(missing_csrf)["code"] == "csrf_failed"

    logout = client.post("/api/v1/auth/logout", headers=csrf_headers(client))
    assert logout.status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401

    wrong = client.post(
        "/api/v1/auth/login",
        json={"email": "learner@example.com", "password": "wrongpass1"},
    )
    assert wrong.status_code == 401
    assert api_error(wrong)["code"] == "invalid_credentials"

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "learner@example.com", "password": "atlaspass123"},
    )
    assert login.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 200


def test_password_reset_is_single_use(client: TestClient) -> None:
    """A reset token changes the password once and revokes old sessions."""

    register(client, email="reset@example.com")
    old_session = client.cookies.get("atlas_session")

    requested = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "reset@example.com"},
    )
    assert requested.status_code == 202
    token = requested.json()["debug_reset_token"]
    assert token

    confirm = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": token, "new_password": "brandnew123"},
    )
    assert confirm.status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401

    reused = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": token, "new_password": "another123"},
    )
    assert reused.status_code == 422
    assert api_error(reused)["code"] == "invalid_reset_token"

    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset@example.com", "password": "atlaspass123"},
    )
    assert old_login.status_code == 401
    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset@example.com", "password": "brandnew123"},
    )
    assert new_login.status_code == 200
    assert client.cookies.get("atlas_session") != old_session


def test_origin_and_validation_errors_are_stable(client: TestClient) -> None:
    """Rejected origins and invalid input keep the canonical error shape."""

    rejected = client.post(
        "/api/v1/auth/register",
        json={
            "email": "origin@example.com",
            "password": "atlaspass123",
            "display_name": "Origin",
        },
        headers={"Origin": "https://evil.example"},
    )
    assert rejected.status_code == 403
    assert api_error(rejected)["code"] == "origin_rejected"

    weak = client.post(
        "/api/v1/auth/register",
        json={
            "email": "weak@example.com",
            "password": "onlyletters",
            "display_name": "Weak",
        },
    )
    assert weak.status_code == 422
    assert api_error(weak)["code"] == "validation_error"
    assert any(item["field"] == "body.password" for item in api_error(weak)["details"])
