"""Swiggy MCP login: OAuth 2.1 + PKCE with Dynamic Client Registration.

Flow: register a client (once) -> open the Swiggy consent page in your browser
-> you log in with phone + OTP -> Swiggy redirects to http://localhost:<port>/callback
-> we swap the code for tokens and keep them in ~/.desicart (file mode 600).

The phone number and OTP are typed by you on Swiggy's page. This code never sees them.
"""

from __future__ import annotations

import base64
import hashlib
import http.server
import json
import os
import secrets
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path

import httpx

from ..config import HOME, settings

TOKENS = HOME / "tokens.json"
CLIENT = HOME / "client.json"


def _write_private(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(data, f)


def _read(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return None


class SwiggyAuth:
    def __init__(self, base: str | None = None, port: int | None = None):
        self.base = (base or settings.swiggy_base).rstrip("/")
        self.port = port or settings.oauth_port
        self.redirect_uri = f"http://localhost:{self.port}/callback"
        self._meta: dict | None = None

    # ---------------------------------------------------------------- discovery
    def metadata(self) -> dict:
        if self._meta is None:
            try:
                r = httpx.get(f"{self.base}/.well-known/oauth-authorization-server", timeout=15)
                r.raise_for_status()
                self._meta = r.json()
            except Exception:
                self._meta = {}
            self._meta.setdefault("authorization_endpoint", f"{self.base}/auth/authorize")
            self._meta.setdefault("token_endpoint", f"{self.base}/auth/token")
            self._meta.setdefault("registration_endpoint", f"{self.base}/auth/register")
        return self._meta

    def client_id(self) -> str:
        info = _read(CLIENT) or {}
        if info.get("redirect_uri") == self.redirect_uri and info.get("client_id"):
            return info["client_id"]
        r = httpx.post(self.metadata()["registration_endpoint"], json={
            "client_name": "desi-cart (local)",
            "redirect_uris": [self.redirect_uri],
            "grant_types": ["authorization_code", "refresh_token"],
            "response_types": ["code"],
            "token_endpoint_auth_method": "none",
        }, timeout=15)
        r.raise_for_status()
        cid = r.json()["client_id"]
        _write_private(CLIENT, {"client_id": cid, "redirect_uri": self.redirect_uri})
        return cid

    # ---------------------------------------------------------------- login
    def login(self, open_browser: bool = True, timeout_s: int = 180) -> dict:
        cid = self.client_id()
        verifier = secrets.token_urlsafe(48)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        state = secrets.token_urlsafe(16)
        url = self.metadata()["authorization_endpoint"] + "?" + urllib.parse.urlencode({
            "response_type": "code", "client_id": cid, "redirect_uri": self.redirect_uri,
            "code_challenge": challenge, "code_challenge_method": "S256",
            "state": state, "scope": "mcp:tools",
        })
        result: dict = {}

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                result.update({k: v[0] for k, v in q.items()})
                ok = "code" in q and q.get("state", [""])[0] == state
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                msg = "Logged in. You can close this tab." if ok else "Login failed. Check the terminal."
                self.wfile.write(f"<html><body style='font-family:sans-serif'><h3>Desi Cart</h3><p>{msg}</p></body></html>".encode())

            def log_message(self, *a):  # silence
                pass

        server = http.server.HTTPServer(("localhost", self.port), Handler)
        thread = threading.Thread(target=server.handle_request, daemon=True)
        thread.start()
        print(f"\nOpen this link to log in to Swiggy (phone + OTP):\n{url}\n")
        if open_browser:
            webbrowser.open(url)
        thread.join(timeout_s)
        server.server_close()
        if result.get("state") != state or "code" not in result:
            raise RuntimeError(f"Login did not complete: {result.get('error_description') or result or 'timed out'}")
        return self._token_request({
            "grant_type": "authorization_code", "code": result["code"],
            "code_verifier": verifier, "redirect_uri": self.redirect_uri, "client_id": cid,
        })

    # ---------------------------------------------------------------- tokens
    def _token_request(self, body: dict) -> dict:
        url = self.metadata()["token_endpoint"]
        r = httpx.post(url, json=body, timeout=20)           # Swiggy documents a JSON body
        if r.status_code in (400, 415) and "invalid_grant" not in r.text:
            r = httpx.post(url, data=body, timeout=20)       # standard form body fallback
        if r.status_code >= 400:
            raise RuntimeError(f"Token request failed ({r.status_code}): {r.text[:200]}")
        tok = r.json()
        tok["expires_at"] = time.time() + float(tok.get("expires_in", 432000))
        _write_private(TOKENS, tok)
        return tok

    def refresh(self) -> dict:
        tok = _read(TOKENS) or {}
        if not tok.get("refresh_token"):
            raise RuntimeError("No refresh token. Run: desicart login")
        return self._token_request({"grant_type": "refresh_token", "refresh_token": tok["refresh_token"],
                                    "client_id": (_read(CLIENT) or {}).get("client_id")})

    def token(self, force_refresh: bool = False) -> str:
        """Bearer token for MCP calls. Refreshes when under 60 s remain or when forced (after a 401)."""
        tok = _read(TOKENS)
        if not tok:
            raise RuntimeError("Not logged in. Run: desicart login")
        if force_refresh or tok.get("expires_at", 0) - time.time() < 60:
            try:
                tok = self.refresh()
            except Exception as e:
                raise RuntimeError(f"Session expired ({e}). Run: desicart login") from e
        return tok["access_token"]

    @staticmethod
    def logged_in() -> bool:
        tok = _read(TOKENS)
        return bool(tok and tok.get("access_token"))

    @staticmethod
    def logout() -> None:
        for p in (TOKENS,):
            if p.exists():
                p.unlink()
