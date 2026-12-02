"""Simple text similarity over stored answers.

Token-based cosine similarity with stopword removal. Deliberately simple
and dependency-free: good enough to surface genuinely related past answers
for the AI assist feature, and easy to explain in an interview.
"""
import math
import re
from collections import Counter

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "what",
    "how", "why", "when", "where", "which", "who", "do", "does", "did",
    "can", "could", "should", "would", "i", "you", "he", "she", "it",
    "we", "they", "of", "to", "in", "on", "for", "with", "and", "or",
    "but", "if", "then", "so", "as", "at", "by", "from", "this", "that",
}


def tokenize(text: str) -> Counter:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return Counter(w for w in words if w not in STOPWORDS and len(w) > 1)


def cosine_similarity(a: Counter, b: Counter) -> float:
    if not a or not b:
        return 0.0
    common = set(a) & set(b)
    dot = sum(a[w] * b[w] for w in common)
    norm_a = math.sqrt(sum(v * v for v in a.values()))
    norm_b = math.sqrt(sum(v * v for v in b.values()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def find_similar_answers(query_text: str, answers, limit: int = 3, min_score: float = 0.05):
    """answers: iterable of (answer, question_title) tuples.

    Returns a list of dicts sorted by similarity, highest first.
    """
    query_tokens = tokenize(query_text)
    scored = []
    for answer, question_title in answers:
        # Match against the answer body plus its question title: the title
        # carries the topical signal, the body carries the substance.
        doc_tokens = tokenize(f"{question_title} {answer.body}")
        sim = cosine_similarity(query_tokens, doc_tokens)
        if sim >= min_score:
            scored.append(
                {
                    "answer_id": answer.id,
                    "question_id": answer.question_id,
                    "question_title": question_title,
                    "body": answer.body,
                    "similarity": round(sim, 3),
                }
            )
    scored.sort(key=lambda item: item["similarity"], reverse=True)
    return scored[:limit]
