"""Tiny LLM wrapper that always returns JSON matching a schema.

Anthropic: forced tool call. OpenAI: json_schema response format.
Claude CLI: the Claude Code command line under your own Claude login, no API key (text only).
Local: any OpenAI-compatible server (Ollama by default, or a hosted open-model API) over plain HTTP.
Images (for photos of handwritten lists) are passed as base64.
"""

from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass

import httpx

from .config import settings

LOCAL_DEFAULT_BASE = "http://localhost:11434/v1"   # Ollama
LOCAL_DEFAULT_MODEL = "gemma3:4b"


def llm_available(provider: str | None = None) -> bool:
    """True when the configured provider has what it needs to be called."""
    provider = (provider or settings.llm_provider).lower()
    if provider == "local":
        return True
    if provider == "claude-cli":
        return shutil.which("claude") is not None
    return bool(os.environ.get({"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY"}.get(provider, "")))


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
        elif self.provider == "claude-cli":
            self._exe = shutil.which("claude")
            if not self._exe:
                raise RuntimeError("Claude Code is not installed (no 'claude' on PATH).")
        elif self.provider == "local":
            self.base_url = os.environ.get("DESICART_LLM_BASE_URL", LOCAL_DEFAULT_BASE).rstrip("/")
            self.api_key = os.environ.get("DESICART_LLM_API_KEY", "")
            if self.model.startswith("claude"):
                self.model = LOCAL_DEFAULT_MODEL
        else:
            raise ValueError(f"Unknown LLM provider: {self.provider}")

    def json(self, system: str, user: str, schema: dict, image: bytes | None = None,
             image_mime: str = "image/jpeg", max_tokens: int = 1500) -> LLMResult:
        t0 = time.perf_counter()
        if self.provider == "claude-cli":
            return self._cli_json(system, user, schema, image, t0)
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

        parts: list[dict] = [{"type": "text", "text": user}]
        if image:
            url = f"data:{image_mime};base64,{base64.b64encode(image).decode()}"
            parts.insert(0, {"type": "image_url", "image_url": {"url": url}})

        if self.provider == "local":
            return self._local_json(system, parts, schema, max_tokens, t0)

        # OpenAI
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

    def _local_json(self, system: str, parts: list[dict], schema: dict, max_tokens: int,
                    t0: float) -> LLMResult:
        """OpenAI-compatible chat call. Asks for the schema; falls back to plain JSON mode
        for servers that do not support json_schema."""
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        body = {
            "model": self.model, "temperature": 0, "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": parts}],
            "response_format": {"type": "json_schema", "json_schema": {"name": "emit", "schema": schema}},
        }
        url = f"{self.base_url}/chat/completions"
        try:
            r = httpx.post(url, json=body, headers=headers, timeout=300)
        except httpx.ConnectError as e:
            raise RuntimeError(f"No model server at {self.base_url}. Is Ollama running?") from e
        if r.status_code == 400:
            body["response_format"] = {"type": "json_object"}
            body["messages"][0]["content"] = (system + "\n\nReply with one JSON object matching this schema:\n"
                                              + json.dumps(schema))
            r = httpx.post(url, json=body, headers=headers, timeout=300)
        if r.status_code >= 400:
            raise RuntimeError(f"Model server error ({r.status_code}): {r.text[:200]}")
        out = r.json()
        text = out["choices"][0]["message"].get("content") or "{}"
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            data = {}
        u = out.get("usage") or {}
        return LLMResult(data, time.perf_counter() - t0,
                         u.get("prompt_tokens", 0), u.get("completion_tokens", 0))

    def _cli_json(self, system: str, user: str, schema: dict, image: bytes | None, t0: float) -> LLMResult:
        """One non-interactive Claude Code call: no tools, no project settings, schema-checked output."""
        if image:
            raise RuntimeError("Photo input is not supported with the claude-cli provider.")
        r = subprocess.run(
            [self._exe, "-p", "--model", self.model, "--system-prompt", system, "--tools", "",
             "--setting-sources", "", "--output-format", "json", "--json-schema", json.dumps(schema)],
            input=user, capture_output=True, text=True, encoding="utf-8", timeout=180,
            cwd=tempfile.gettempdir(),
        )
        try:
            out = json.loads(r.stdout)
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Claude CLI failed: {(r.stderr or r.stdout)[:200]}") from e
        if out.get("is_error"):
            raise RuntimeError(f"Claude CLI error: {str(out.get('result'))[:200]}")
        data = out.get("structured_output")
        if not isinstance(data, dict):
            try:
                data = json.loads(out.get("result") or "{}")
            except json.JSONDecodeError:
                data = {}
        u = out.get("usage") or {}
        return LLMResult(data, time.perf_counter() - t0,
                         u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                         + u.get("cache_read_input_tokens", 0), u.get("output_tokens", 0))
