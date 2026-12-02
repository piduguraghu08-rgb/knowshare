"""AI answer assistance.

Given a question, we retrieve similar past answers (see similarity.py) and
draft an answer outline. The language model call sits behind a provider
interface:

- OpenAIProvider: used when OPENAI_API_KEY is set in the environment.
- LocalFallbackProvider: no key needed. Builds the outline from the
  retrieved similar answers by extracting their key points, so the feature
  works (and is tested) with no external service at all.
"""
import re
from abc import ABC, abstractmethod

import httpx

from .config import OPENAI_API_KEY, OPENAI_MODEL


class LLMProvider(ABC):
    name = "base"

    @abstractmethod
    def draft_outline(self, question_text: str, similar: list[dict]) -> tuple[list[str], str]:
        """Return (outline_points, draft_text)."""
        raise NotImplementedError


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if len(p.strip()) > 25]


class LocalFallbackProvider(LLMProvider):
    name = "local-fallback"

    def draft_outline(self, question_text: str, similar: list[dict]) -> tuple[list[str], str]:
        outline: list[str] = [f"Open with a direct answer to: {question_text.strip()}"]
        seen = set()
        for item in similar:
            for sentence in _sentences(item["body"]):
                key = sentence.lower()[:60]
                if key in seen:
                    continue
                seen.add(key)
                outline.append(f"Point from a past answer: {sentence}")
                if len(outline) >= 6:
                    break
            if len(outline) >= 6:
                break
        if len(outline) == 1:
            outline.append("Explain the core idea in plain language, one idea per paragraph.")
            outline.append("Add a concrete example from your own experience.")
        outline.append("Close with a short summary and one practical takeaway.")

        draft_lines = ["Draft outline:"]
        draft_lines += [f"{i}. {point}" for i, point in enumerate(outline, start=1)]
        return outline, "\n".join(draft_lines)


class OpenAIProvider(LLMProvider):
    name = "openai"

    def __init__(self, api_key: str, model: str = OPENAI_MODEL):
        self.api_key = api_key
        self.model = model

    def draft_outline(self, question_text: str, similar: list[dict]) -> tuple[list[str], str]:
        context = "\n\n".join(
            f"Past answer to '{item['question_title']}': {item['body'][:800]}" for item in similar
        ) or "No similar past answers were found."
        prompt = (
            "You help a writer draft an answer outline for a Q&A site.\n"
            f"Question: {question_text}\n\n"
            f"Related past answers for reference:\n{context}\n\n"
            "Return a numbered outline of 4 to 6 points the answer should cover, "
            "then one line starting with 'Draft:' followed by a two-sentence draft opening."
        )
        response = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.4,
            },
            timeout=30.0,
        )
        response.raise_for_status()
        text = response.json()["choices"][0]["message"]["content"].strip()
        outline = []
        draft = text
        for line in text.splitlines():
            cleaned = re.sub(r"^\d+[.)]\s*", "", line).strip()
            if cleaned and not cleaned.lower().startswith("draft:"):
                outline.append(cleaned)
            if cleaned.lower().startswith("draft:"):
                draft = cleaned
        if not outline:
            outline = [text]
        return outline, draft


def get_provider() -> LLMProvider:
    if OPENAI_API_KEY:
        return OpenAIProvider(OPENAI_API_KEY)
    return LocalFallbackProvider()
