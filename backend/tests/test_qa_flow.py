from tests.conftest import auth_headers


def _make_topic(client, token, name="Programming"):
    response = client.post("/topics", json={"name": name}, headers=auth_headers(token))
    assert response.status_code in (201, 409), response.text
    topics = client.get("/topics", headers=auth_headers(token)).json()
    return next(t for t in topics if t["name"] == name)


def test_topic_create_and_follow_toggle(client, alice):
    topic = _make_topic(client, alice["access_token"])
    first = client.post(f"/topics/{topic['id']}/follow", headers=auth_headers(alice["access_token"]))
    assert first.json()["following"] is True
    second = client.post(f"/topics/{topic['id']}/follow", headers=auth_headers(alice["access_token"]))
    assert second.json()["following"] is False


def test_question_and_answer_flow(client, alice, bob):
    topic = _make_topic(client, alice["access_token"])
    created = client.post(
        "/questions",
        json={
            "title": "How does dependency injection work in Spring Boot?",
            "body": "I keep seeing beans and annotations. How does the container decide what to inject?",
            "topic_id": topic["id"],
        },
        headers=auth_headers(alice["access_token"]),
    )
    assert created.status_code == 201, created.text
    question = created.json()
    assert question["status"] == "published"

    answer = client.post(
        f"/questions/{question['id']}/answers",
        json={
            "body": "Spring creates beans and injects them where you declare dependencies, "
            "usually through constructor injection, so classes stay testable."
        },
        headers=auth_headers(bob["access_token"]),
    )
    assert answer.status_code == 201, answer.text
    assert answer.json()["status"] == "published"

    answers = client.get(f"/questions/{question['id']}/answers").json()
    assert len(answers) == 1
    assert "constructor injection" in answers[0]["body"]

    detail = client.get(f"/questions/{question['id']}")
    assert detail.status_code == 200
    assert detail.json()["answer_count"] == 1


def test_question_requires_auth(client):
    response = client.post(
        "/questions",
        json={"title": "A perfectly reasonable question title", "body": "body"},
    )
    assert response.status_code == 401


def test_view_is_logged_as_event(client, alice):
    topics = client.get("/topics").json()
    created = client.post(
        "/questions",
        json={"title": "What is a REST API in simple words?", "body": "Explain it like I am new."},
        headers=auth_headers(alice["access_token"]),
    )
    question_id = created.json()["id"]
    client.get(f"/questions/{question_id}", headers=auth_headers(alice["access_token"]))
    events = client.get("/events", headers=auth_headers(alice["access_token"])).json()
    assert any(e["event_type"] == "view" and e["question_id"] == question_id for e in events)
