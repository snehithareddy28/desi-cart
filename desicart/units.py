"""Parse pack sizes like '500 g', '2 x 200 ml', 'Pack of 6' and work out how many packs to buy."""

from __future__ import annotations

import math
import re

from .models import Qty

_UNIT = {
    "kg": "kg", "kgs": "kg", "kilo": "kg", "g": "g", "gm": "g", "gms": "g", "gram": "g", "grams": "g",
    "l": "l", "ltr": "l", "litre": "l", "liter": "l", "ml": "ml",
    "pc": "pc", "pcs": "pc", "piece": "pc", "pieces": "pc", "unit": "pc", "units": "pc",
    "n": "pc", "nos": "pc", "no": "pc",
}
_NUM = r"(\d+(?:\.\d+)?)"
_U = r"(kgs?|kilo|gms?|grams?|g|ltr|litre|liter|l|ml|pcs?|pieces?|units?|nos?|n)\b"


def parse_pack(desc: str | None) -> Qty | None:
    """Pack size in base units (g, ml or pc). Returns None if it cannot tell."""
    if not desc:
        return None
    s = desc.lower().replace(",", "")
    # "2 x 200 g" / "200 g x 2"
    m = re.search(rf"{_NUM}\s*[x×]\s*{_NUM}\s*{_U}", s)
    if m:
        n, v, u = float(m.group(1)), float(m.group(2)), _norm_unit(m.group(3))
        return _to_base(Qty(n * v, u))
    m = re.search(rf"{_NUM}\s*{_U}\s*[x×]\s*{_NUM}", s)
    if m:
        v, u, n = float(m.group(1)), _norm_unit(m.group(2)), float(m.group(3))
        return _to_base(Qty(n * v, u))
    # first plain "500 g" / "1 kg" / "6 pcs" ("280 g (Pack of 4)" is 280 g in total)
    m = re.search(rf"{_NUM}\s*{_U}", s)
    if m:
        return _to_base(Qty(float(m.group(1)), _norm_unit(m.group(2))))
    # "pack of 6" with no weight
    m = re.search(r"pack of\s*(\d+)", s)
    if m:
        return Qty(float(m.group(1)), "pc")
    return None


def approx_mass(desc: str | None) -> float | None:
    """For loose produce sold per piece: '1 pc (approx. 200-300 g)' -> 250 g."""
    if not desc:
        return None
    s = desc.lower()
    m = re.search(r"(\d+)\s*-\s*(\d+)\s*(g|gm|gms|kg)", s)
    if m:
        lo, hi = float(m.group(1)), float(m.group(2))
        mult = 1000.0 if m.group(3) == "kg" else 1.0
        return (lo + hi) / 2 * mult
    m = re.search(r"approx\.?\s*(\d+(?:\.\d+)?)\s*(g|gm|gms|kg)", s)
    if m:
        return float(m.group(1)) * (1000.0 if m.group(2) == "kg" else 1.0)
    return None


def _norm_unit(u: str) -> str:
    u = u.lower()
    if u in _UNIT:
        return _UNIT[u]
    return _UNIT.get(u.rstrip("s"), "pc")


def _to_base(q: Qty) -> Qty:
    kind, amount = q.base()
    if kind == "mass":
        return Qty(amount, "g")
    if kind == "volume":
        return Qty(amount, "ml")
    return Qty(amount, "pc")


def packs_needed(requested: Qty | None, pack: Qty | None, desc: str | None = None) -> tuple[int, float]:
    """How many packs to add, and how well that fits the request (0..1).

    - No quantity asked: 1 pack, neutral fit 0.6 (size hints are scored elsewhere).
    - "2 packet": exactly 2 packs.
    - "aadha kilo" with a 500 g pack: 1 pack, fit 1.0. With a 1 kg pack: 1 pack, fit 0.0.
    - "1 dozen anda" with a 6-pc pack: 2 packs.
    """
    if requested is None:
        return 1, 0.6
    kind, want = requested.base()
    if kind == "packs":
        return max(1, int(round(want))), 0.8
    if pack is None:
        # Size unknown: buy the count asked for if it is a piece count, else one.
        return (max(1, int(round(want))) if kind == "pieces" else 1), 0.3
    pkind, have = pack.base()
    if pkind == "pieces" and kind in ("mass", "volume"):
        approx = approx_mass(desc)
        if approx and kind == "mass":
            pkind, have = "mass", approx
    if kind == "pieces" and pkind != "pieces":
        # "2 Dove soap" and each pack is one 125 g bar: buy one pack per piece.
        return max(1, int(round(want))), 0.5
    if pkind != kind or have <= 0:
        return 1, 0.2
    ratio = want / have
    n = max(1, int(math.floor(ratio + 0.5)))
    if n * have < 0.85 * want:      # never noticeably under-buy: 4 lemons from 3-packs -> 2 packs
        n += 1
    fit = 1.0 - min(1.0, abs(n * have - want) / want)
    return n, round(fit, 3)
