from app.ai_assist import LocalFallbackProvider, get_provider
from tests.conftest import auth_headers


def _seed_knowledge(client, alice, bob):
    question = client.post(
        "/questions",
        json={
            "title": "How do I reduce database latency in a Spring Boot service?",
            "body": "Our PostgreSQL queries are slow under load and response times keep growing.",
        },
        headers=auth_headers(alice["access_token"]),
    ).json()
    client.post(
        f"/questions/{question['id']}/answers",
        json={
            "body": "Start by measuring the slow queries with an explain plan. "
            "Most latency came from missing indexes on the columns used in filters. "
            "Adding the right index cut our query time by a large margin. "
            "Connection pool sizing was the second fix that mattered."
        },
        headers=auth_headers(bob["access_token"]),
    )
    return question


def test_provider_is_local_fallback_without_key():
    provider = get_provider()
    assert isinstance(provider, LocalFallbackProvider)
    assert provider.name == "local-fallback"


def test_fallback_outline_uses_retrieved_answers():
    provider = LocalFallbackProvider()
    similar = [
        {
            "question_title": "How do I reduce database latency?",
            "body": "Adding the right index cut our query time by a large margin. "
            "Connection pool sizing was the second fix that mattered.",
        }
    ]
    outline, draft = provider.draft_outline("How do I reduce database latency?", similar)
    assert len(outline) >= 3
    assert any("index" in point.lower() for point in outline)
    assert "Draft outline" in draft


def test_assist_endpoint_returns_outline_and_sources(client, alice, bob):
    _seed_knowledge(client, alice, bob)
    response = client.post(
        "/assist/answer-outline",
        json={"question_text": "How can I reduce database latency in my service?"},
        headers=auth_headers(alice["access_token"]),
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["provider"] == "local-fallback"
    assert len(data["outline"]) >= 3
    assert len(data["similar_answers"]) >= 1
    assert data["similar_answers"][0]["similarity"] > 0
    assert "database latency" in data["similar_answers"][0]["question_title"].lower()


def test_assist_logs_answer_start_event(client, alice):
    response = client.post(
        "/assist/answer-outline",
        json={"question_text": "What is eventual consistency in distributed systems?"},
        headers=auth_headers(alice["access_token"]),
    )
    assert response.status_code == 200
    events = client.get("/events", headers=auth_headers(alice["access_token"])).json()
    assert any(e["event_type"] == "answer_start" for e in events)


def test_assist_requires_auth(client):
    response = client.post("/assist/answer-outline", json={"question_text": "Anything at all?"})
    assert response.status_code == 401
