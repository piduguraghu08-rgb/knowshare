from tests.conftest import auth_headers, register


def test_register_returns_token_and_user(client, alice):
    assert alice["access_token"]
    assert alice["user"]["email"] == "alice@example.com"
    assert alice["user"]["is_moderator"] is False


def test_first_user_is_moderator(client, moderator):
    assert moderator["user"]["is_moderator"] is True


def test_register_duplicate_email_rejected(client, alice):
    response = client.post(
        "/auth/register",
        json={"email": "alice@example.com", "name": "Copy", "password": "password123"},
    )
    assert response.status_code == 409


def test_register_invalid_email_rejected(client):
    response = client.post(
        "/auth/register",
        json={"email": "not-an-email", "name": "Bad", "password": "password123"},
    )
    assert response.status_code == 422


def test_login_success_and_failure(client, alice):
    ok = client.post("/auth/login", json={"email": "alice@example.com", "password": "password123"})
    assert ok.status_code == 200
    assert ok.json()["access_token"]

    bad = client.post("/auth/login", json={"email": "alice@example.com", "password": "wrong-password"})
    assert bad.status_code == 401


def test_me_requires_auth(client, alice):
    anonymous = client.get("/auth/me")
    assert anonymous.status_code == 401

    response = client.get("/auth/me", headers=auth_headers(alice["access_token"]))
    assert response.status_code == 200
    assert response.json()["email"] == "alice@example.com"
