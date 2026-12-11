"""Settings from environment variables (or a .env file in the repo root)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv(Path.cwd() / ".env")
except Exception:  # dotenv is optional at runtime
    pass

HOME = Path(os.environ.get("DESICART_HOME", Path.home() / ".desicart"))


def _f(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return default


@dataclass
class Settings:
    llm_provider: str = os.environ.get("DESICART_LLM_PROVIDER", "anthropic")   # anthropic | openai | local | claude-cli
    llm_model: str = os.environ.get("DESICART_LLM_MODEL", "claude-haiku-5-5")
    asr_provider: str = os.environ.get("DESICART_ASR_PROVIDER", "sarvam")      # sarvam | openai | whisper
    asr_model: str = os.environ.get("DESICART_ASR_MODEL", "")
    swiggy_base: str = os.environ.get("SWIGGY_MCP_BASE", "https://mcp.swiggy.com")
    oauth_port: int = int(os.environ.get("DESICART_OAUTH_PORT", "8765"))
    # Guest-mode coordinates for searches when no saved address is chosen (Koramangala).
    lat: float = _f("DESICART_LAT", 12.9352)
    lng: float = _f("DESICART_LNG", 77.6245)


settings = Settings()
