import os
import sys
import tempfile

# Use a throwaway SQLite database for the whole test session, set before
# the app package is imported so config picks it up.
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp.name}"
os.environ.pop("OPENAI_API_KEY", None)  # tests must exercise the local fallback

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


def register(client: TestClient, email: str, name: str, password: str = "password123"):
    response = client.post(
        "/auth/register",
        json={"email": email, "name": name, "password": password},
    )
    assert response.status_code == 201, response.text
    return response.json()


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def moderator(client):
    # First registered user in a fresh database is the moderator.
    return register(client, "mod@example.com", "Mod Mary")


# alice and bob depend on moderator so the moderator is always the first
# account created, regardless of which test file pytest runs first.
@pytest.fixture(scope="session")
def alice(client, moderator):
    return register(client, "alice@example.com", "Alice")


@pytest.fixture(scope="session")
def bob(client, moderator):
    return register(client, "bob@example.com", "Bob")
