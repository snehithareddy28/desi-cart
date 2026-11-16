"""Scoring for the parse benchmark."""

from __future__ import annotations

import re
from collections import defaultdict

from rapidfuzz import fuzz, process

from desicart.lexicon import CANON, ITEM_SYNONYMS
from desicart.models import ParsedItem, Qty

_CANON = sorted(CANON)

# English names that mean the same product. Scorer-only: the parser never sees this.
EQUIV = {"fenugreek leaves": "methi leaves", "cheese slices": "cheese", "okra": "lady finger",
         "hen eggs": "eggs", "curd rice": "curd rice", "whole wheat atta": "atta", "wheat flour": "atta",
         "gram flour": "besan", "semolina": "sooji", "rava": "sooji", "cilantro": "coriander leaves"}


def canon(name: str) -> str:
    n = re.sub(r"[^a-z0-9 ]", " ", (name or "").lower()).strip()
    n = re.sub(r"\s+", " ", n)
    if n in EQUIV:
        return EQUIV[n]
    if n in ITEM_SYNONYMS:
        return ITEM_SYNONYMS[n]
    if n.endswith("es") and n[:-2] in CANON:
        return n[:-2]
    if n.endswith("s") and n[:-1] in CANON:
        return n[:-1]
    if n in CANON:
        return n
    hit = process.extractOne(n, _CANON, scorer=fuzz.ratio, score_cutoff=90)
    return hit[0] if hit else n


def same_item(a: str, b: str) -> bool:
    """'toned milk' ~ 'milk' (same head noun, one is a refinement); 'coriander powder' !~ 'coriander leaves'."""
    a, b = canon(a), canon(b)
    if a == b:
        return True
    ta, tb = a.split(), b.split()
    if ta and tb and ta[-1] == tb[-1] and (set(ta) <= set(tb) or set(tb) <= set(ta)):
        return True
    return fuzz.ratio(a, b) >= 90


def qty_equal(a: Qty | None, b: Qty | None) -> bool:
    if a is None or b is None:
        return a is None and b is None
    ka, va = a.base()
    kb, vb = b.base()
    counts = {"packs", "pieces"}
    if ka in counts and kb in counts:
        if "dozen" in (a.unit, b.unit) and a.unit != b.unit:
            return abs(va - vb) < 1e-6
        return abs(a.value - b.value) < 1e-6
    return ka == kb and abs(va - vb) < 1e-6


def brand_equal(a: str | None, b: str | None) -> bool:
    if not a or not b:
        return not a and not b
    return fuzz.ratio(a.lower().replace("'", ""), b.lower().replace("'", "")) >= 80


def align(gold: list[ParsedItem], pred: list[ParsedItem]) -> list[tuple[ParsedItem | None, ParsedItem | None]]:
    """Greedy one-to-one alignment on item name, in list order."""
    pairs, used = [], set()
    for g in gold:
        j = next((j for j, p in enumerate(pred) if j not in used and same_item(g.name, p.name)), None)
        if j is None:
            pairs.append((g, None))
        else:
            used.add(j)
            pairs.append((g, pred[j]))
    pairs.extend((None, p) for j, p in enumerate(pred) if j not in used)
    return pairs


def score(gold_rows: list[dict], preds: dict[str, list[ParsedItem]]) -> dict:
    """Returns overall and per-tag metrics."""
    buckets: dict[str, dict] = defaultdict(lambda: defaultdict(float))
    errors = []
    for row in gold_rows:
        gold = [ParsedItem.from_dict(g) for g in row["items"]]
        pred = preds.get(row["id"], [])
        pairs = align(gold, pred)
        tp = sum(1 for g, p in pairs if g and p)
        fp = sum(1 for g, p in pairs if p and not g)
        fn = sum(1 for g, p in pairs if g and not p)
        qty_ok = sum(1 for g, p in pairs if g and p and qty_equal(g.qty, p.qty))
        brand_ok = sum(1 for g, p in pairs if g and p and brand_equal(g.brand, p.brand))
        size_ok = sum(1 for g, p in pairs if g and p and (g.size_hint or None) == (p.size_hint or None))
        exact = int(fp == 0 and fn == 0 and qty_ok == tp and brand_ok == tp and size_ok == tp)
        if not exact:
            errors.append({"id": row["id"], "text": row["text"],
                           "gold": [g.to_dict() for g in gold], "pred": [p.to_dict() for p in pred]})
        for tag in ["all", *row["tags"]]:
            b = buckets[tag]
            b["n"] += 1
            b["tp"] += tp
            b["fp"] += fp
            b["fn"] += fn
            b["qty_ok"] += qty_ok
            b["brand_ok"] += brand_ok
            b["size_ok"] += size_ok
            b["exact"] += exact
    out = {}
    for tag, b in buckets.items():
        p = b["tp"] / max(1, b["tp"] + b["fp"])
        r = b["tp"] / max(1, b["tp"] + b["fn"])
        out[tag] = {
            "n": int(b["n"]),
            "item_p": round(p, 3), "item_r": round(r, 3),
            "item_f1": round(2 * p * r / max(1e-9, p + r), 3),
            "qty_acc": round(b["qty_ok"] / max(1, b["tp"]), 3),
            "brand_acc": round(b["brand_ok"] / max(1, b["tp"]), 3),
            "size_acc": round(b["size_ok"] / max(1, b["tp"]), 3),
            "exact": round(b["exact"] / max(1, b["n"]), 3),
        }
    return {"metrics": out, "errors": errors}
