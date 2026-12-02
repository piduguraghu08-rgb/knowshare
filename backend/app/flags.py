"""Feature flags with deterministic A/B assignment.

Assignment is a stable hash of the user id, so a user always lands in the
same variant without any stored state. Anonymous users get the control
variant. The feed endpoint reads the same assignment, so the flag and the
ranking behavior can never drift apart.
"""
import hashlib

# Static flag defaults. In production these would come from a flag service;
# the shape (name -> enabled) is the part the product code depends on.
FEATURE_FLAGS = {
    "ai_assist_enabled": True,
    "moderation_queue_enabled": True,
    "new_feed_ranking": True,  # gates the A/B experiment below
}


def feed_variant_for_user(user_id: int | None) -> str:
    """Return 'control' or 'treatment' for the feed ranking experiment."""
    if user_id is None:
        return "control"
    digest = hashlib.sha256(f"feed-ranking:{user_id}".encode()).hexdigest()
    return "treatment" if int(digest[:8], 16) % 2 == 0 else "control"


def flags_for_user(user_id: int | None) -> dict:
    return {
        "user_id": user_id,
        "feed_ranking_variant": feed_variant_for_user(user_id),
        "flags": dict(FEATURE_FLAGS),
    }
