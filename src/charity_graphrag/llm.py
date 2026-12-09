"""Small provider-agnostic LLM wrapper.

Set LLM_PROVIDER to "anthropic" or "openai" (and the matching API key).
With no provider set, an offline extractive fallback is used so the project
runs end to end without any API key.
"""

from __future__ import annotations

import os
from typing import Protocol


class LLM(Protocol):
    def complete(self, system: str, prompt: str) -> str: ...


class AnthropicLLM:
    def __init__(self, model: str | None = None):
        import anthropic

        self.client = anthropic.Anthropic()
        self.model = model or os.getenv("LLM_MODEL", "claude-sonnet-5-5")

    def complete(self, system: str, prompt: str) -> str:
        msg = self.client.messages.create(
            model=self.model, max_tokens=800, system=system,
            messages=[{"role": "user", "content": prompt}],
        )
        return msg.content[0].text


class OpenAILLM:
    def __init__(self, model: str | None = None):
        from openai import OpenAI

        self.client = OpenAI()
        self.model = model or os.getenv("LLM_MODEL", "gpt-4o-mini")

    def complete(self, system: str, prompt: str) -> str:
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        )
        return resp.choices[0].message.content or ""


class ExtractiveLLM:
    """Offline fallback: lists the retrieved sources instead of generating prose."""

    def complete(self, system: str, prompt: str) -> str:
        blocks = [b for b in prompt.split("\n\n") if b.startswith("[CC ")]
        lines = [b.splitlines()[0] for b in blocks]
        return "Most relevant charities (offline mode, no LLM configured):\n" + "\n".join(
            f"- {line}" for line in lines
        )


def get_llm() -> LLM:
    provider = os.getenv("LLM_PROVIDER", "").lower()
    if provider == "anthropic":
        return AnthropicLLM()
    if provider == "openai":
        return OpenAILLM()
    return ExtractiveLLM()
