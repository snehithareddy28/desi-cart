"""Minimal MCP client over streamable HTTP (JSON-RPC 2.0).

Deliberately small and dependency-light: initialize, tools/list, tools/call.
Handles plain JSON and SSE responses, the Mcp-Session-Id header,
401 -> token refresh, and 429 Retry-After.
"""

from __future__ import annotations

import itertools
import json
import time
from typing import Callable

import httpx

PROTOCOL_VERSION = "2025-06-18"


class MCPError(RuntimeError):
    def __init__(self, message: str, code: int | None = None, status: int | None = None):
        super().__init__(message)
        self.code = code
        self.status = status


def parse_sse(body: str, want_id: int | None) -> dict | None:
    """Return the JSON-RPC message with id == want_id from an SSE body."""
    data_lines: list[str] = []
    found = None
    for line in body.splitlines() + [""]:
        if line.startswith("data:"):
            data_lines.append(line[5:].lstrip())
        elif line == "" and data_lines:
            try:
                msg = json.loads("\n".join(data_lines))
            except json.JSONDecodeError:
                msg = None
            data_lines = []
            if isinstance(msg, dict) and (want_id is None or msg.get("id") == want_id):
                found = msg
    return found


class MCPHttpClient:
    def __init__(self, url: str, get_token: Callable[[bool], str] | None = None, timeout: float = 30.0):
        """get_token(force_refresh) -> bearer token. None for unauthenticated servers."""
        self.url = url
        self.get_token = get_token
        self.session_id: str | None = None
        self._ids = itertools.count(1)
        self._http = httpx.Client(timeout=timeout)
        self._initialized = False

    # ------------------------------------------------------------ low level
    def _headers(self, force_refresh: bool = False) -> dict:
        h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self._initialized:
            h["MCP-Protocol-Version"] = PROTOCOL_VERSION
        if self.session_id:
            h["Mcp-Session-Id"] = self.session_id
        if self.get_token:
            h["Authorization"] = f"Bearer {self.get_token(force_refresh)}"
        return h

    def _post(self, payload: dict) -> dict | None:
        want_id = payload.get("id")
        refreshed = False
        waited = False
        while True:
            r = self._http.post(self.url, json=payload, headers=self._headers(force_refresh=refreshed))
            if r.status_code == 401 and self.get_token and not refreshed:
                refreshed = True
                continue
            if r.status_code == 429 and not waited:
                waited = True
                time.sleep(min(30.0, float(r.headers.get("Retry-After", "5") or 5)))
                continue
            break
        if "mcp-session-id" in r.headers:
            self.session_id = r.headers["mcp-session-id"]
        if r.status_code == 202 or want_id is None:
            return None
        if r.status_code >= 400:
            raise MCPError(f"HTTP {r.status_code}: {r.text[:300]}", status=r.status_code)
        ctype = r.headers.get("content-type", "")
        msg = parse_sse(r.text, want_id) if "text/event-stream" in ctype else r.json()
        if msg is None:
            raise MCPError("Empty response from MCP server")
        if "error" in msg:
            err = msg["error"]
            raise MCPError(err.get("message", str(err)), code=err.get("code"))
        return msg.get("result")

    def _request(self, method: str, params: dict | None = None) -> dict:
        if not self._initialized and method != "initialize":
            self.initialize()
        return self._post({"jsonrpc": "2.0", "id": next(self._ids), "method": method,
                           "params": params or {}}) or {}

    # ------------------------------------------------------------ MCP methods
    def initialize(self) -> dict:
        res = self._post({"jsonrpc": "2.0", "id": next(self._ids), "method": "initialize", "params": {
            "protocolVersion": PROTOCOL_VERSION, "capabilities": {},
            "clientInfo": {"name": "desi-cart", "version": "0.1.0"}}}) or {}
        self._initialized = True
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        return res

    def list_tools(self) -> list[dict]:
        tools, cursor = [], None
        while True:
            res = self._request("tools/list", {"cursor": cursor} if cursor else {})
            tools.extend(res.get("tools", []))
            cursor = res.get("nextCursor")
            if not cursor:
                return tools

    def call_tool(self, name: str, arguments: dict) -> dict:
        return self._request("tools/call", {"name": name, "arguments": arguments})

    def close(self) -> None:
        self._http.close()
