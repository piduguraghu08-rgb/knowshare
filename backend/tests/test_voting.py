from tests.conftest import auth_headers


def _setup_question_with_answer(client, alice, bob):
    question = client.post(
        "/questions",
        json={
            "title": "Why is my Kafka consumer lag growing?",
            "body": "The consumer group falls behind during peak traffic every morning.",
        },
        headers=auth_headers(alice["access_token"]),
    ).json()
    answer = client.post(
        f"/questions/{question['id']}/answers",
        json={"body": "Lag usually means processing is slower than production; add partitions or speed up the handler."},
        headers=auth_headers(bob["access_token"]),
    ).json()
    return question, answer


def test_upvote_question_and_toggle_off(client, alice, bob):
    question, _ = _setup_question_with_answer(client, alice, bob)
    up = client.post(
        "/votes",
        json={"target_type": "question", "target_id": question["id"]},
        headers=auth_headers(bob["access_token"]),
    )
    assert up.status_code == 200, up.text
    assert up.json()["vote_count"] == 1
    assert up.json()["voted"] is True

    again = client.post(
        "/votes",
        json={"target_type": "question", "target_id": question["id"]},
        headers=auth_headers(bob["access_token"]),
    )
    assert again.json()["vote_count"] == 0
    assert again.json()["voted"] is False


def test_upvote_answer(client, alice, bob):
    question, answer = _setup_question_with_answer(client, alice, bob)
    response = client.post(
        "/votes",
        json={"target_type": "answer", "target_id": answer["id"]},
        headers=auth_headers(alice["access_token"]),
    )
    assert response.json()["vote_count"] == 1


def test_vote_missing_target_404(client, alice):
    response = client.post(
        "/votes",
        json={"target_type": "question", "target_id": 999999},
        headers=auth_headers(alice["access_token"]),
    )
    assert response.status_code == 404


def test_vote_requires_auth(client):
    response = client.post("/votes", json={"target_type": "question", "target_id": 1})
    assert response.status_code == 401
