"""End-to-end pipeline: input (text / voice / photo) -> parsed items -> matches -> Instamart cart.

It stops at the cart. Paying happens in the Swiggy app.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from . import parse_rules
from .config import settings
from .matcher import MatchConfig, Matcher
from .models import Match, ParsedItem
from .swiggy.client import SafeInstamart


@dataclass
class Plan:
    text: str
    items: list[ParsedItem]
    matches: list[Match]
    timings: dict[str, float] = field(default_factory=dict)
    meta: dict = field(default_factory=dict)

    def total(self) -> float:
        return sum(m.line_total() for m in self.matches if m.chosen)

    def needs_input(self) -> list[Match]:
        return [m for m in self.matches if m.needs_clarification]


class DesiCart:
    def __init__(self, client, parser: str = "rules", match_cfg: MatchConfig | None = None,
                 llm=None, address_id: str | None = None):
        """parser: 'rules' | 'llm' | 'llm+hints'. llm is required for the llm modes and for re-rank."""
        self.client = client if isinstance(client, SafeInstamart) else SafeInstamart(client)
        self.parser = parser
        self.llm = llm
        self.address_id = address_id
        self.matcher = Matcher(self.client, match_cfg or MatchConfig(), llm=llm, address_id=address_id,
                               lat=settings.lat, lng=settings.lng)

    # ------------------------------------------------------------------ parse
    def parse_text(self, text: str) -> tuple[list[ParsedItem], dict]:
        if self.parser == "rules":
            return parse_rules.parse(text), {}
        from . import parse_llm

        if self.llm is None:
            raise RuntimeError("LLM parser selected but no LLM configured")
        return parse_llm.parse(text, self.llm, hints=self.parser == "llm+hints")

    def transcribe(self, audio: bytes, filename: str = "audio.wav") -> tuple[str, dict]:
        from .asr import transcribe

        return transcribe(audio, filename)

    def parse_image(self, image: bytes, mime: str = "image/jpeg") -> tuple[list[ParsedItem], dict]:
        from . import parse_llm

        if self.llm is None:
            raise RuntimeError("Photo input needs an LLM key (vision model)")
        return parse_llm.parse_image(image, mime, self.llm)

    # ------------------------------------------------------------------ plan
    def plan_items(self, items: list[ParsedItem], text: str = "", meta: dict | None = None) -> Plan:
        t0 = time.perf_counter()
        matches = [self.matcher.match(it)[0] for it in items]
        return Plan(text, items, matches, {"match_s": time.perf_counter() - t0}, meta or {})

    def plan(self, text: str) -> Plan:
        t0 = time.perf_counter()
        items, meta = self.parse_text(text)
        t1 = time.perf_counter()
        p = self.plan_items(items, text, meta)
        p.timings["parse_s"] = t1 - t0
        return p

    # ------------------------------------------------------------------ cart
    def apply(self, matches: list[Match], merge: bool = True) -> dict:
        """Write chosen items to the Instamart cart. update_cart replaces the whole cart,
        so by default we read the current cart and add to it rather than wiping it."""
        lines: dict[str, dict] = {}
        if merge:
            current = self.client.call("get_cart", {})
            for it in current.get("items") or []:
                lines[it["spinId"]] = {"spinId": it["spinId"], "skuId": it.get("skuId"),
                                       "quantity": int(it.get("quantity", 1))}
        for m in matches:
            if not m.chosen or m.needs_clarification:
                continue
            c = m.chosen
            if c.spin_id in lines:
                lines[c.spin_id]["quantity"] += m.packs
            else:
                lines[c.spin_id] = {"spinId": c.spin_id, "skuId": c.sku_id, "quantity": m.packs}
        args: dict = {"items": list(lines.values())}
        if self.address_id:
            args["selectedAddressId"] = self.address_id
        else:
            args.update({"latitude": settings.lat, "longitude": settings.lng})
        return self.client.call("update_cart", args)
