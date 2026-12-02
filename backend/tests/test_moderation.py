from app.moderation import score_text
from tests.conftest import auth_headers

SPAM_BODY = (
    "FREE MONEY! Click here to buy now, this crypto giveaway is 100% guaranteed. "
    "Visit http://spam.example.com and http://spam2.example.com and http://spam3.example.com today."
)


def test_scorer_flags_spam_text():
    score, reasons = score_text(SPAM_BODY)
    assert score >= 0.5
    assert any("spam keywords" in r for r in reasons)
    assert any("links" in r for r in reasons)


def test_scorer_passes_normal_text():
    score, _ = score_text(
        "I migrated our service to Kubernetes last spring and the deploy time dropped a lot. "
        "The main lesson was to keep health checks simple and honest."
    )
    assert score < 0.5


def test_spam_question_routed_to_queue_and_hidden_from_feed(client, alice, moderator):
    created = client.post(
        "/questions",
        json={"title": "FREE MONEY crypto giveaway buy now", "body": SPAM_BODY},
        headers=auth_headers(alice["access_token"]),
    )
    assert created.status_code == 201, created.text
    question = created.json()
    assert question["status"] == "pending_review"
    assert question["moderation_score"] >= 0.5

    feed = client.get("/feed").json()
    assert all(item["id"] != question["id"] for item in feed)

    queue = client.get("/moderation/queue", headers=auth_headers(moderator["access_token"]))
    assert queue.status_code == 200
    items = [i for i in queue.json() if i["item_type"] == "question" and i["item_id"] == question["id"]]
    assert len(items) == 1
    assert items[0]["moderation_reasons"]


def test_queue_requires_moderator(client, alice):
    response = client.get("/moderation/queue", headers=auth_headers(alice["access_token"]))
    assert response.status_code == 403


def test_moderator_can_approve_and_remove(client, alice, bob, moderator):
    spam_answer_question = client.post(
        "/questions",
        json={
            "title": "What is a good way to learn SQL joins?",
            "body": "I understand single tables but joins confuse me.",
        },
        headers=auth_headers(alice["access_token"]),
    ).json()
    spam_answer = client.post(
        f"/questions/{spam_answer_question['id']}/answers",
        json={"body": SPAM_BODY},
        headers=auth_headers(bob["access_token"]),
    ).json()
    assert spam_answer["status"] == "pending_review"
    assert client.get(f"/questions/{spam_answer_question['id']}/answers").json() == []

    approve = client.post(
        f"/moderation/answer/{spam_answer['id']}",
        json={"action": "approve"},
        headers=auth_headers(moderator["access_token"]),
    )
    assert approve.status_code == 200
    answers = client.get(f"/questions/{spam_answer_question['id']}/answers").json()
    assert len(answers) == 1

    spam_question = client.post(
        "/questions",
        json={"title": "FREE MONEY crypto giveaway buy now", "body": SPAM_BODY},
        headers=auth_headers(bob["access_token"]),
    ).json()
    remove = client.post(
        f"/moderation/question/{spam_question['id']}",
        json={"action": "remove"},
        headers=auth_headers(moderator["access_token"]),
    )
    assert remove.status_code == 200
    assert client.get(f"/questions/{spam_question['id']}").status_code == 404
