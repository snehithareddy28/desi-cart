"""Speech to text for code-mixed Indian speech.

Providers:
- sarvam (default): Sarvam's speech-to-text, built for Indian languages and code-mixing.
  Needs SARVAM_API_KEY. Model name via DESICART_ASR_MODEL (check Sarvam's docs for the current one).
- openai: Whisper-family transcription with a grocery prompt. Needs OPENAI_API_KEY.
"""

from __future__ import annotations

import os
import time

import httpx

from .config import settings

PROMPT = ("Indian grocery shopping list, Hinglish or code-mixed. Words like pyaaz, aloo, doodh, "
          "dahi, aadha kilo, dedh litre, packet, Amul, Nandini, Aashirvaad, Maggi.")


def transcribe(audio: bytes, filename: str = "audio.wav", provider: str | None = None) -> tuple[str, dict]:
    provider = (provider or settings.asr_provider).lower()
    t0 = time.perf_counter()
    if provider == "sarvam":
        key = os.environ.get("SARVAM_API_KEY")
        if not key:
            raise RuntimeError("Set SARVAM_API_KEY, or DESICART_ASR_PROVIDER=openai.")
        model = settings.asr_model or "saarika:v2.5"
        r = httpx.post(
            "https://api.sarvam.ai/speech-to-text",
            headers={"api-subscription-key": key},
            files={"file": (filename, audio)},
            data={"model": model, "language_code": "unknown"},
            timeout=60,
        )
        r.raise_for_status()
        body = r.json()
        text = body.get("transcript") or body.get("text") or ""
        return text.strip(), {"latency_s": time.perf_counter() - t0, "provider": "sarvam",
                              "language": body.get("language_code")}
    if provider == "openai":
        from openai import OpenAI

        model = settings.asr_model or "gpt-4o-transcribe"
        resp = OpenAI().audio.transcriptions.create(model=model, file=(filename, audio), prompt=PROMPT)
        return resp.text.strip(), {"latency_s": time.perf_counter() - t0, "provider": "openai"}
    raise ValueError(f"Unknown ASR provider: {provider}")
