from app.flags import feed_variant_for_user
from tests.conftest import auth_headers, register


def test_flags_endpoint_and_deterministic_variant(client, alice):
    response = client.get("/flags", headers=auth_headers(alice["access_token"]))
    assert response.status_code == 200
    data = response.json()
    assert data["feed_ranking_variant"] in ("control", "treatment")
    assert data["feed_ranking_variant"] == feed_variant_for_user(data["user_id"])
    # Deterministic: same user, same variant, every time.
    assert feed_variant_for_user(42) == feed_variant_for_user(42)
    anonymous = client.get("/flags").json()
    assert anonymous["feed_ranking_variant"] == "control"


def test_feed_default_for_new_user_orders_by_votes(client, alice, bob):
    low = client.post(
        "/questions",
        json={"title": "What is a hash map in simple terms?", "body": "Explain with an example please."},
        headers=auth_headers(alice["access_token"]),
    ).json()
    high = client.post(
        "/questions",
        json={
            "title": "How do I prepare for a system design interview?",
            "body": "I have two weeks and want a practical study plan.",
        },
        headers=auth_headers(alice["access_token"]),
    ).json()
    client.post(
        "/votes",
        json={"target_type": "question", "target_id": high["id"]},
        headers=auth_headers(bob["access_token"]),
    )
    carol = register(client, "carol@example.com", "Carol")
    feed = client.get("/feed", headers=auth_headers(carol["access_token"])).json()
    ids = [item["id"] for item in feed]
    assert high["id"] in ids and low["id"] in ids
    assert ids.index(high["id"]) < ids.index(low["id"])


def test_followed_topic_boosts_feed(client, alice, bob):
    topic = client.post(
        "/topics", json={"name": "Databases"}, headers=auth_headers(alice["access_token"])
    )
    if topic.status_code == 201:
        topic_id = topic.json()["id"]
    else:
        topic_id = next(t["id"] for t in client.get("/topics").json() if t["name"] == "Databases")

    dave = register(client, "dave@example.com", "Dave")
    client.post(f"/topics/{topic_id}/follow", headers=auth_headers(dave["access_token"]))

    in_topic = client.post(
        "/questions",
        json={
            "title": "When should I add an index to a table?",
            "body": "My queries filter on two columns most of the time.",
            "topic_id": topic_id,
        },
        headers=auth_headers(bob["access_token"]),
    ).json()
    feed = client.get("/feed", headers=auth_headers(dave["access_token"])).json()
    assert feed[0]["id"] == in_topic["id"]


def test_event_logging_endpoint(client, alice):
    created = client.post(
        "/events",
        json={"event_type": "click", "metadata": {"source": "feed"}},
        headers=auth_headers(alice["access_token"]),
    )
    assert created.status_code == 201
    bad = client.post(
        "/events",
        json={"event_type": "teleport"},
        headers=auth_headers(alice["access_token"]),
    )
    assert bad.status_code == 422
