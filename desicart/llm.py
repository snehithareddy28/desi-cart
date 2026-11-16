"""Tiny LLM wrapper that always returns JSON matching a schema.

Anthropic: forced tool call. OpenAI: json_schema response format.
Images (for photos of handwritten lists) are passed as base64.
"""

from __future__ import annotations

import base64
import json
import os
import time
from dataclasses import dataclass

from .config import settings


@dataclass
class LLMResult:
    data: dict
    latency_s: float
    input_tokens: int = 0
    output_tokens: int = 0


class LLM:
    def __init__(self, provider: str | None = None, model: str | None = None):
        self.provider = (provider or settings.llm_provider).lower()
        self.model = model or settings.llm_model
        if self.provider == "anthropic":
            import anthropic

            self._client = anthropic.Anthropic()
        elif self.provider == "openai":
            from openai import OpenAI

            self._client = OpenAI()
            if self.model.startswith("claude"):
                self.model = os.environ.get("DESICART_OPENAI_MODEL", "gpt-4.1-mini")
        else:
            raise ValueError(f"Unknown LLM provider: {self.provider}")

    def json(self, system: str, user: str, schema: dict, image: bytes | None = None,
             image_mime: str = "image/jpeg", max_tokens: int = 1500) -> LLMResult:
        t0 = time.perf_counter()
        if self.provider == "anthropic":
            content: list[dict] = []
            if image:
                content.append({"type": "image", "source": {
                    "type": "base64", "media_type": image_mime,
                    "data": base64.b64encode(image).decode()}})
            content.append({"type": "text", "text": user})
            resp = self._client.messages.create(
                model=self.model, max_tokens=max_tokens, temperature=0, system=system,
                tools=[{"name": "emit", "description": "Return the structured result.",
                        "input_schema": schema}],
                tool_choice={"type": "tool", "name": "emit"},
                messages=[{"role": "user", "content": content}],
            )
            data = next((b.input for b in resp.content if getattr(b, "type", "") == "tool_use"), {})
            return LLMResult(data, time.perf_counter() - t0,
                             resp.usage.input_tokens, resp.usage.output_tokens)

        # OpenAI
        parts: list[dict] = [{"type": "text", "text": user}]
        if image:
            url = f"data:{image_mime};base64,{base64.b64encode(image).decode()}"
            parts.insert(0, {"type": "image_url", "image_url": {"url": url}})
        resp = self._client.chat.completions.create(
            model=self.model, temperature=0,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": parts}],
            response_format={"type": "json_schema",
                             "json_schema": {"name": "emit", "schema": schema}},
        )
        data = json.loads(resp.choices[0].message.content or "{}")
        u = resp.usage
        return LLMResult(data, time.perf_counter() - t0,
                         getattr(u, "prompt_tokens", 0), getattr(u, "completion_tokens", 0))
