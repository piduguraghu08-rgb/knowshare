"""Transparent, rule-based content moderation scorer.

Every rule is a plain, inspectable check. Each contributes points to a
0.0-1.0 score and records a human-readable reason, so a reviewer can see
exactly why an item was routed to the queue.

Routing rule: score >= MODERATION_THRESHOLD -> status "pending_review"
(the item stays out of the main feed until a moderator approves it).
"""
import re

from .config import MODERATION_THRESHOLD

SPAM_KEYWORDS = [
    "free money",
    "make money fast",
    "buy now",
    "click here",
    "crypto giveaway",
    "work from home and earn",
    "100% guaranteed",
    "limited time offer",
    "act now",
    "cheap pills",
    "casino bonus",
    "loan approved instantly",
    "send me your password",
    "verify your account now",
]

_URL_RE = re.compile(r"https?://|www\.", re.IGNORECASE)


def _repetition_ratio(text: str) -> float:
    words = re.findall(r"\w+", text.lower())
    if len(words) < 8:
        return 0.0
    unique = len(set(words))
    return 1.0 - (unique / len(words))


def score_text(text: str) -> tuple[float, list[str]]:
    """Return (score, reasons). Score is clamped to [0.0, 1.0]."""
    reasons: list[str] = []
    score = 0.0
    lowered = text.lower()

    hits = [kw for kw in SPAM_KEYWORDS if kw in lowered]
    if hits:
        points = min(0.6, 0.3 * len(hits))
        score += points
        reasons.append(f"spam keywords found: {', '.join(hits)} (+{points:.2f})")

    link_count = len(_URL_RE.findall(text))
    if link_count >= 3:
        score += 0.35
        reasons.append(f"excessive links: {link_count} (+0.35)")
    elif link_count == 2:
        score += 0.15
        reasons.append(f"multiple links: {link_count} (+0.15)")

    repetition = _repetition_ratio(text)
    if repetition > 0.55:
        score += 0.3
        reasons.append(f"highly repetitive text (ratio {repetition:.2f}) (+0.30)")
    elif repetition > 0.4:
        score += 0.15
        reasons.append(f"repetitive text (ratio {repetition:.2f}) (+0.15)")

    stripped = text.strip()
    if len(stripped) < 10:
        score += 0.25
        reasons.append("very short content (+0.25)")

    letters = [c for c in text if c.isalpha()]
    if len(letters) >= 20:
        upper_ratio = sum(1 for c in letters if c.isupper()) / len(letters)
        if upper_ratio > 0.7:
            score += 0.2
            reasons.append("mostly uppercase text (+0.20)")

    return round(min(score, 1.0), 3), reasons


def route_status(text: str) -> tuple[str, float, list[str]]:
    score, reasons = score_text(text)
    status = "pending_review" if score >= MODERATION_THRESHOLD else "published"
    return status, score, reasons
