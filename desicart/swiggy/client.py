"""Instamart clients.

- LiveInstamart: the real Swiggy MCP server (needs `desicart login`).
- MockInstamart (mock.py): offline fixture catalogue for tests and demos.
- ReplayInstamart: record read-only results once, replay them for reproducible evals.
- SafeInstamart: wraps any of the above and refuses anything that could place an order.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Protocol

from ..config import settings
from .transport import MCPHttpClient

# Only these tools can ever be called. Everything that pays or places an order is absent.
ALLOWED_TOOLS = {"get_addresses", "search_products", "your_go_to_items", "get_cart",
                 "update_cart", "clear_cart"}
BLOCKED_TOOLS = {"checkout", "confirm_order", "get_payment_options", "check_payment_status",
                 "apply_coupon", "create_address", "delete_address", "place_food_order"}
READ_ONLY = {"get_addresses", "search_products", "your_go_to_items", "get_cart"}


class CheckoutBlocked(PermissionError):
    pass


class SwiggyToolError(RuntimeError):
    pass


class InstamartClient(Protocol):
    def call(self, tool: str, args: dict[str, Any]) -> dict: ...


def unwrap(result: dict) -> dict:
    """MCP tools/call result -> Swiggy `data` payload. Raises on success=false."""
    payload: Any = result.get("structuredContent")
    if isinstance(payload, dict) and set(payload) == {"result"}:
        inner = payload["result"]            # some servers wrap primitive returns
        if isinstance(inner, str):
            try:
                payload = json.loads(inner)
            except json.JSONDecodeError:
                payload = None
        else:
            payload = inner
    if payload is None:
        texts = [c.get("text", "") for c in result.get("content", []) if c.get("type") == "text"]
        joined = "\n".join(texts).strip()
        try:
            payload = json.loads(joined) if joined else {}
        except json.JSONDecodeError:
            if result.get("isError"):
                raise SwiggyToolError(joined[:300])
            return {"text": joined}
    if result.get("isError") and not (isinstance(payload, dict) and payload.get("success")):
        msg = payload.get("error", {}).get("message") if isinstance(payload, dict) else None
        raise SwiggyToolError(msg or str(payload)[:300])
    if isinstance(payload, dict) and payload.get("success") is False:
        err = payload.get("error") or {}
        raise SwiggyToolError(err.get("message") if isinstance(err, dict) else str(err))
    if isinstance(payload, dict) and "data" in payload:
        return payload["data"] or {}
    return payload if isinstance(payload, dict) else {"value": payload}


class LiveInstamart:
    def __init__(self, auth=None, url: str | None = None):
        from .oauth import SwiggyAuth

        self.auth = auth or SwiggyAuth()
        self.mcp = MCPHttpClient(url or f"{settings.swiggy_base}/im", get_token=self.auth.token)

    def call(self, tool: str, args: dict[str, Any]) -> dict:
        return unwrap(self.mcp.call_tool(tool, args))

    def list_tools(self) -> list[dict]:
        return self.mcp.list_tools()


class SafeInstamart:
    """Hard guardrail. No setting turns this off: checkout happens in the Swiggy app, by you."""

    def __init__(self, inner: InstamartClient, log: list | None = None):
        self.inner = inner
        self.log = log if log is not None else []

    def call(self, tool: str, args: dict[str, Any]) -> dict:
        if tool not in ALLOWED_TOOLS:
            raise CheckoutBlocked(f"Desi Cart never calls '{tool}'. Review and pay in the Swiggy app.")
        self.log.append({"tool": tool, "args": args})
        return self.inner.call(tool, args)


class ReplayInstamart:
    """Records read-only responses to a JSONL file and serves them back.

    Used only for your own benchmark queries, so ablations run on identical
    search results. mode: 'replay' (cache only), 'record' (cache, else live).
    """

    def __init__(self, path: str | Path, live: InstamartClient | None = None, mode: str = "replay"):
        self.path = Path(path)
        self.live = live
        self.mode = mode
        self.cache: dict[str, dict] = {}
        self.misses = 0
        if self.path.exists():
            for line in self.path.read_text().splitlines():
                if line.strip():
                    rec = json.loads(line)
                    self.cache[rec["key"]] = rec["data"]

    @staticmethod
    def key(tool: str, args: dict) -> str:
        return hashlib.sha1(json.dumps([tool, args], sort_keys=True).encode()).hexdigest()

    def call(self, tool: str, args: dict[str, Any]) -> dict:
        if tool not in READ_ONLY:
            return {"items": [], "note": "cart calls are not replayed"}
        k = self.key(tool, args)
        if k in self.cache:
            return self.cache[k]
        if self.mode != "record" or self.live is None:
            self.misses += 1
            return {"products": []} if tool == "search_products" else {}
        data = self.live.call(tool, args)
        self.cache[k] = data
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as f:
            f.write(json.dumps({"key": k, "tool": tool, "args": args, "data": data}, ensure_ascii=False) + "\n")
        return data
