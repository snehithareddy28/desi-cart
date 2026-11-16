"""Turn one parsed item into the right Instamart variation and pack count.

Retrieve: search_products (1-2 queries) + the user's go-to items.
Score each variation on four signals, all 0..1:
  name   does the product name actually match the item (and not a look-alike)?
  brand  matches the brand said, or neutral if none was said
  size   how close packs x pack size gets to the quantity asked
  goto   the user has bought this product before
  embed  (optional) multilingual embedding similarity of the list line to the title
Optionally an LLM re-ranks the top few. Low confidence -> ask the user.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Iterable

from rapidfuzz import fuzz

from .lexicon import HINDI_DISPLAY, ITEM_SYNONYMS
from .models import Candidate, Match, ParsedItem
from .units import packs_needed, parse_pack

# Product-type words. If a candidate has one the user did not say, it is probably a look-alike
# ("Onion Rings", "Potato Chips", "Milk Bikis Biscuits", "Coriander Powder", "Tea Bags").
_TYPE_WORDS_RAW = {
    "chips", "rings", "biscuits", "bikis", "cookies", "ketchup", "sauce", "tea", "bags",
    "cereal", "flakes", "chocos", "noodles", "juice", "powder", "oil", "soap", "bhujia",
    "namkeen", "pickle", "paste", "frozen", "seeds", "candy", "chocolate", "shake", "drink",
    "cake", "bread", "puree", "soup", "spread", "jam", "ghee", "curd", "butter", "paneer",
    "cheese", "yogurt", "lassi", "buttermilk", "coated", "flavoured", "mix",
}

# Phrases in product titles that mean a canonical item ("Bathing Bar" is soap, "Dahi" is curd).
TITLE_EQUIV = {
    "bathing bar": "bath soap", "beauty bar": "bath soap", "washing powder": "detergent powder",
    "chakki atta": "atta", "majjige": "buttermilk", "mosaru": "curd", "yoghurt": "curd",
    "hen egg": "eggs", "drinking water": "water",
}


def _stem(t: str) -> str:
    return t[:-1] if len(t) > 3 and t.endswith("s") else t


def _toks(s: str) -> list[str]:
    return [_stem(t) for t in re.findall(r"[a-z0-9]+", s.lower())]


TYPE_WORDS = {_stem(w) for w in _TYPE_WORDS_RAW}


def _title_tokens(title: str) -> set[str]:
    """Title tokens plus canonical words they stand for (dahi -> curd, pyaz -> onion)."""
    low = title.lower()
    toks = set(_toks(low))
    for t in list(toks):
        canon = ITEM_SYNONYMS.get(t)
        if canon:
            toks.update(_toks(canon))
    for phrase, canon in TITLE_EQUIV.items():
        if phrase in low:
            toks.update(_toks(canon))
    return toks


@dataclass
class MatchConfig:
    use_goto: bool = True
    use_size: bool = True
    use_typeword_penalty: bool = True
    use_fallback_query: bool = True
    use_rerank: bool = False          # LLM re-rank of the top candidates
    use_embed: bool = False           # add multilingual-e5 similarity (needs the [embed] extra)
    w_name: float = 0.45
    w_brand: float = 0.20
    w_size: float = 0.20
    w_goto: float = 0.15
    w_embed: float = 0.25
    clarify_below: float = 0.55
    allow_ask: bool = True            # baselines set False: a naive agent never asks
    tiebreak: str = "price"           # price | search (keep Swiggy's ranking order)
    top_k: int = 6
    label: str = "full"

    def name_str(self) -> str:
        return self.label


@dataclass
class Retrieval:
    queries: list[str] = field(default_factory=list)
    calls: int = 0


def candidates_from(products: Iterable[dict], from_go_to: bool = False) -> list[Candidate]:
    out = []
    for p in products or []:
        for v in p.get("variations") or []:
            price = v.get("price") or {}
            desc = v.get("quantityDescription") or ""
            out.append(Candidate(
                product_id=str(p.get("productId") or p.get("parentProductId") or ""),
                spin_id=str(v.get("spinId") or ""), sku_id=str(v.get("skuId") or ""),
                name=v.get("displayName") or p.get("displayName") or "",
                brand=v.get("brandName") or p.get("brand") or "",
                quantity_desc=desc,
                mrp=float(price.get("mrp") or 0), price=float(price.get("offerPrice") or price.get("mrp") or 0),
                in_stock=bool(v.get("isInStockAndAvailable", p.get("inStock", True))),
                promoted=bool(p.get("isPromoted")), pack=parse_pack(desc), from_go_to=from_go_to,
            ))
    return out


def name_score(item: ParsedItem, cand: Candidate, typeword_penalty: bool = True) -> float:
    head = _toks(item.name)
    cname = cand.name.lower()
    ctoks = _title_tokens(cname)
    hindi = HINDI_DISPLAY.get(item.name)
    # The head noun (last word: "oil" in "cooking oil") matters most; modifiers less.
    if len(head) > 1:
        cover = 0.7 * (head[-1] in ctoks) + 0.3 * sum(1 for t in head[:-1] if t in ctoks) / (len(head) - 1)
    else:
        cover = float(bool(head) and head[0] in ctoks)
    if hindi and hindi in cname:
        cover = max(cover, 1.0)
    fuzzy = fuzz.token_set_ratio(item.query().lower(), cname) / 100
    score = 0.6 * cover + 0.4 * fuzzy
    if typeword_penalty:
        said = set(_toks(f"{item.name} {item.variant or ''} {item.raw}"))
        said |= {_stem(w) for t in list(said) for w in _toks(ITEM_SYNONYMS.get(t, ""))}
        extra = {w for w in set(_toks(cname)) if w in TYPE_WORDS and w not in said and w not in head}
        # A type word that is just another name for the item (dahi for curd) is fine.
        extra = {w for w in extra if not (ITEM_SYNONYMS.get(w) and set(_toks(ITEM_SYNONYMS[w])) <= set(head))}
        score -= 0.3 * min(2, len(extra))
    if item.variant:
        vt = _toks(item.variant)
        if vt and all(t in ctoks for t in vt):
            score += 0.1
    return max(0.0, min(1.0, score))


def brand_score(item: ParsedItem, cand: Candidate) -> float:
    if not item.brand:
        return 0.5
    b = item.brand.lower()
    hay = f"{cand.brand} {cand.name}".lower()
    return 1.0 if fuzz.partial_ratio(b, hay) >= 85 else 0.0


def _size_hint_fit(item: ParsedItem, cand: Candidate, pool: list[Candidate]) -> float | None:
    if not item.size_hint or not cand.pack:
        return None
    same = sorted({c.pack.value for c in pool if c.product_id == cand.product_id and c.pack})
    if len(same) < 2:
        return 0.6
    pos = same.index(cand.pack.value) / (len(same) - 1)
    return {"large": pos, "small": 1 - pos, "medium": 1 - abs(pos - 0.5) * 2}.get(item.size_hint, 0.6)


def embed_query(item: ParsedItem) -> str:
    """What gets embedded for the list line: the parsed query, plus the words actually said."""
    q = item.query()
    return f"{q}; {item.raw}" if item.raw and item.raw.lower() != q.lower() else q


# Raw e5 cosines for grocery titles sit in ~0.75-0.91. A fixed scale (not per-pool min-max) keeps
# "nothing here fits" pools low, so the matcher still asks instead of confidently guessing.
EMBED_LO, EMBED_HI = 0.80, 0.90


def embed_scores(item: ParsedItem, pool: list[Candidate]) -> list[float]:
    """Embedding similarity of the list line to each title, scaled to 0..1."""
    from .embed import similarities

    sims = similarities(embed_query(item), [c.name for c in pool])
    return [min(1.0, max(0.0, (s - EMBED_LO) / (EMBED_HI - EMBED_LO))) for s in sims]


def score_pool(item: ParsedItem, pool: list[Candidate], cfg: MatchConfig, go_to_ids: set[str]) -> list[Candidate]:
    emb = embed_scores(item, pool) if cfg.use_embed and pool else [0.0] * len(pool)
    for c, e in zip(pool, emb):
        n = name_score(item, c, cfg.use_typeword_penalty)
        b = brand_score(item, c)
        packs, fit = packs_needed(item.qty, c.pack, c.quantity_desc)
        hint = _size_hint_fit(item, c, pool)
        if hint is not None and item.qty is None:
            fit = hint
        g = 1.0 if (c.product_id in go_to_ids or c.from_go_to) else 0.0
        total = cfg.w_name * n + cfg.w_brand * b
        if cfg.use_size:
            total += cfg.w_size * fit
        if cfg.use_goto:
            total += cfg.w_goto * g
        if cfg.use_embed:
            total += cfg.w_embed * e
        if not c.in_stock:
            total -= 1.0
        if item.brand and b == 0:
            total -= 0.15          # said a brand, this is a different one
        c.scores = {"name": round(n, 3), "brand": b, "size": round(fit, 3), "goto": g}
        if cfg.use_embed:
            c.scores["embed"] = round(e, 3)
        c.total = round(total, 4)
        c.packs = packs
    # Tie-break: higher score, then in-stock, then cheaper line total (1 x 12 eggs over 2 x 6 if cheaper).
    if cfg.tiebreak == "search":
        return sorted(pool, key=lambda c: (-c.total, not c.in_stock, c.rank))
    return sorted(pool, key=lambda c: (-c.total, not c.in_stock, c.price * c.packs, c.rank))


RERANK_SCHEMA = {
    "type": "object",
    "properties": {
        "choice": {"type": ["integer", "null"], "description": "Index of the best option, or null if none fits."},
        "packs": {"type": "integer", "minimum": 1},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "reason": {"type": "string"},
    },
    "required": ["choice", "packs", "confidence", "reason"],
}

RERANK_SYSTEM = """You pick the right grocery product for one shopping-list line.
Choose the option that is the same kind of product the shopper asked for (not a snack or sauce made from it),
matches any brand they named, and whose pack size times packs is closest to the quantity they asked for.
If nothing is the right kind of product, return choice null. Prefer items they bought before when otherwise equal."""


def llm_rerank(item: ParsedItem, ranked: list[Candidate], llm, k: int = 6) -> tuple[Candidate | None, int, float, str]:
    top = ranked[:k]
    opts = [{"i": i, "name": c.name, "brand": c.brand, "pack": c.quantity_desc, "price": c.price,
             "in_stock": c.in_stock, "bought_before": bool(c.scores.get("goto"))} for i, c in enumerate(top)]
    user = (f"Shopping-list line: {item.raw or item.query()!r}\n"
            f"Parsed: {json.dumps(item.to_dict(), ensure_ascii=False)}\n"
            f"Options:\n{json.dumps(opts, ensure_ascii=False, indent=1)}")
    res = llm.json(RERANK_SYSTEM, user, RERANK_SCHEMA, max_tokens=400)
    d = res.data
    idx = d.get("choice")
    if idx is None or not (0 <= int(idx) < len(top)):
        return None, 1, float(d.get("confidence") or 0), d.get("reason", "")
    return top[int(idx)], max(1, int(d.get("packs") or 1)), float(d.get("confidence") or 0.5), d.get("reason", "")


class Matcher:
    def __init__(self, client, cfg: MatchConfig | None = None, llm=None,
                 address_id: str | None = None, lat: float | None = None, lng: float | None = None):
        self.client = client
        self.cfg = cfg or MatchConfig()
        self.llm = llm
        self.address_id = address_id
        self.lat, self.lng = lat, lng
        self._go_to: list[Candidate] | None = None

    def _loc(self) -> dict:
        if self.address_id:
            return {"addressId": self.address_id}
        return {"latitude": self.lat, "longitude": self.lng}

    def go_to(self) -> list[Candidate]:
        if self._go_to is None:
            self._go_to = []
            if self.address_id and self.cfg.use_goto:
                try:
                    data = self.client.call("your_go_to_items", {"addressId": self.address_id})
                    self._go_to = candidates_from(data.get("products") or data.get("items") or [], from_go_to=True)
                except Exception:
                    self._go_to = []
        return self._go_to

    def search(self, query: str) -> list[Candidate]:
        data = self.client.call("search_products", {"query": query, **self._loc()})
        prods = list(data.get("products") or []) + list(data.get("similarProducts") or [])
        return candidates_from(prods)

    def match(self, item: ParsedItem) -> tuple[Match, Retrieval]:
        cfg = self.cfg
        r = Retrieval()
        go = self.go_to()
        go_ids = {c.product_id for c in go}
        pool: dict[str, Candidate] = {}

        def add(cs: list[Candidate]):
            for c in cs:
                if c.spin_id and c.spin_id not in pool:
                    c.rank = len(pool)
                    pool[c.spin_id] = c

        q1 = item.query()
        r.queries.append(q1)
        r.calls += 1
        add(self.search(q1))
        ranked = score_pool(item, list(pool.values()), cfg, go_ids)
        weak = not ranked or ranked[0].scores.get("name", 0) < 0.6 or not ranked[0].in_stock
        if cfg.use_fallback_query and weak:
            q2 = item.name if item.name != q1 else (item.raw or "")
            if q2 and q2 != q1:
                r.queries.append(q2)
                r.calls += 1
                add(self.search(q2))
        if go:
            add([c for c in go if name_score(item, c) >= 0.6])
        ranked = score_pool(item, list(pool.values()), cfg, go_ids)

        if not ranked:
            return Match(item, [], None, 1, 0.0, True, "no results"), r

        best = ranked[0]
        packs = best.packs
        second = next((c for c in ranked[1:] if c.product_id != best.product_id), None)
        margin = best.total - (second.total if second else 0)
        conf = max(0.0, min(1.0, best.total)) * (0.7 + 0.3 * min(1.0, margin / 0.15))
        reason = "heuristic"

        if cfg.use_rerank and self.llm is not None:
            choice, lpacks, lconf, why = llm_rerank(item, ranked, self.llm, cfg.top_k)
            if choice is None:
                return Match(item, ranked[:cfg.top_k], None, 1, lconf, True, f"llm: {why}"), r
            best, packs, conf, reason = choice, lpacks, 0.5 * conf + 0.5 * lconf, f"llm: {why}"

        unsure = cfg.allow_ask and (best.scores.get("name", 0) < 0.5 or best.total < cfg.clarify_below
                                    or not best.in_stock)
        return Match(item, ranked[:cfg.top_k], best, packs, round(conf, 3), unsure, reason), r
