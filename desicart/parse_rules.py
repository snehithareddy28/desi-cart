"""Deterministic parser for code-mixed grocery lists.

Fast, free and explainable. It is the baseline the LLM parser is measured
against, and its output can be passed to the LLM as hints.

Example:
    >>> [i.to_dict()["name"] for i in parse("do packet Amul Taaza aur aadha kilo pyaaz")]
    ['toned milk', 'onion']
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import lexicon as L
from .models import ParsedItem, Qty

VARIANT_WORDS = {
    "toned": "toned", "double toned": "double toned", "full cream": "full cream",
    "low fat": "low fat", "skimmed": "skimmed", "brown": "brown", "white": "white",
    "multigrain": "multigrain", "organic": "organic", "salted": "salted",
    "unsalted": "unsalted", "fresh": None, "desi": "desi", "masala": "masala",
    "plain": "plain", "sweet": "sweet", "green": None, "red": None,
}

# Brands that almost always mean one product type.
BRAND_DEFAULT = {
    "Maggi": "noodles", "Yippee": "noodles", "Surf Excel": "detergent powder",
    "Ariel": "detergent powder", "Tide": "detergent powder", "Rin": "detergent bar",
    "Vim": "dishwash bar", "Colgate": "toothpaste", "Pepsodent": "toothpaste",
    "Sensodyne": "toothpaste", "Bru": "coffee", "Nescafe": "coffee",
    "Red Label": "tea", "Taj Mahal": "tea", "Aashirvaad": "atta", "Kissan": "tomato ketchup",
    "Bournvita": "health drink", "Horlicks": "health drink", "Harpic": "toilet cleaner",
    "Lizol": "floor cleaner", "Dettol": "antiseptic liquid", "Lay's": "potato chips",
    "Kurkure": "namkeen", "Haldiram's": "namkeen", "Oreo": "biscuits",
    "Good Day": "biscuits", "Parle": "biscuits", "Coca-Cola": "soft drink",
    "Pepsi": "soft drink", "Thums Up": "soft drink", "Sprite": "soft drink",
    "Dairy Milk": "chocolate", "Cadbury": "chocolate", "Saffola": "cooking oil",
    "Fortune": "cooking oil", "Freedom": "sunflower oil", "Gold Winner": "sunflower oil",
    "Daawat": "basmati rice", "India Gate": "basmati rice", "Kohinoor": "basmati rice",
    "Dove": "bath soap", "Lifebuoy": "bath soap", "Santoor": "bath soap",
    "Clinic Plus": "shampoo", "Head & Shoulders": "shampoo", "Epigamia": "greek yogurt",
    "Nandini": "milk", "Heritage": "milk", "Akshayakalpa": "milk",
}

_BRAND_LOOKUP = {b.lower(): b for b in L.BRANDS}
_BRAND_LOOKUP.update(L.BRAND_ALIASES)

# Phrase tables (lowercase, space separated) -> (type, value)
_PHRASES: dict[str, tuple[str, object]] = {}
for k, v in L.ITEM_SYNONYMS.items():
    _PHRASES[k] = ("ITEM", v)
for k, v in VARIANT_WORDS.items():
    _PHRASES.setdefault(k, ("VARIANT", v))
for k, v in _BRAND_LOOKUP.items():
    _PHRASES[k] = ("BRAND", v)          # brand wins over item for e.g. "maggi", "surf"
for k, v in L.BRAND_LINES.items():
    _PHRASES.setdefault(k, ("LINE", v))
_MAX_N = max(len(k.split()) for k in _PHRASES)


@dataclass
class _Buf:
    num: float | None = None
    unit: str | None = None
    size: str | None = None
    brand: str | None = None
    item: str | None = None
    line: str | None = None
    variant: list[str] = field(default_factory=list)
    words: list[str] = field(default_factory=list)
    raw: list[str] = field(default_factory=list)
    qty_after_name: bool = False
    paune: bool = False

    def has_name(self) -> bool:
        return bool(self.item or self.brand or self.words or self.line)

    def has_qty(self) -> bool:
        return self.num is not None or self.unit is not None


def _normalize(text: str) -> str:
    s = text.lower()
    s = s.replace("½", " 0.5 ").replace("¼", " 0.25 ").replace("¾", " 0.75 ")
    s = re.sub(r"(\d)\s*/\s*2\b", lambda m: str(int(m.group(1)) / 2), s)   # 1/2 -> 0.5
    s = re.sub(r"(\d+(?:\.\d+)?)([a-z]+)", r"\1 \2", s)                      # 500g -> 500 g
    s = re.sub(r"[^\w\s.,;&'\-\n]", " ", s)
    s = re.sub(r"\b(\d+)\.(?!\d)", r"\1 ", s)                                 # "2." -> "2"
    return s


def _tokenize(segment: str) -> list[str]:
    return [t for t in re.split(r"\s+", segment.replace("-", " ").strip()) if t]


def _classify(tokens: list[str]) -> list[tuple[str, object, str]]:
    """Greedy longest-phrase match -> [(type, value, surface)]."""
    out: list[tuple[str, object, str]] = []
    i = 0
    while i < len(tokens):
        matched = False
        for n in range(min(_MAX_N, len(tokens) - i), 1, -1):
            phrase = " ".join(tokens[i:i + n])
            if phrase in _PHRASES:
                t, v = _PHRASES[phrase]
                out.append((t, v, phrase))
                i += n
                matched = True
                break
        if matched:
            continue
        tok = tokens[i].strip(".'")
        nxt = tokens[i + 1].strip(".'") if i + 1 < len(tokens) else ""
        if not tok:
            i += 1
            continue
        if re.fullmatch(r"\d+(\.\d+)?", tok):
            out.append(("NUM", float(tok), tok))
        elif tok in L.QUARTER_IF_UNIT_FOLLOWS:
            out.append(("NUM", 0.25, tok) if nxt in L.UNIT_WORDS else ("ITEM", "pav bread", tok))
        elif tok in L.PAUNE:
            out.append(("PAUNE", None, tok))
        elif tok in _PHRASES:
            t, v = _PHRASES[tok]
            out.append((t, v, tok))
        elif tok in L.UNIT_WORDS:
            out.append(("UNIT", L.UNIT_WORDS[tok], tok))
        elif tok in ("a", "an"):
            out.append(("NUM", 1.0, tok) if nxt in L.UNIT_WORDS else ("FILL", None, tok))
        elif tok in L.NUMBER_WORDS:
            out.append(("NUM", float(L.NUMBER_WORDS[tok]), tok))
        elif tok in L.SIZE_HINTS:
            out.append(("SIZE", L.SIZE_HINTS[tok], tok))
        elif tok in L.SPLIT_WORDS:
            out.append(("SPLIT", None, tok))
        elif tok in L.FILLERS:
            out.append(("FILL", None, tok))
        else:
            out.append(("WORD", tok, tok))
        i += 1
    return out


def _flush(buf: _Buf, items: list[ParsedItem]) -> None:
    if not buf.has_name():
        return
    name = buf.item
    if not name and buf.line:
        name = buf.line
    if not name and buf.words:
        name = " ".join(buf.words)
    if not name and buf.brand:
        name = BRAND_DEFAULT.get(buf.brand) or L.ITEM_SYNONYMS.get(buf.brand.lower()) or buf.brand.lower()
    # Keep unknown words that sit next to a known item as variant text ("amul gold" -> gold).
    extra = [w for w in buf.words if buf.item and w not in name.split()]
    variant = " ".join([*buf.variant, *extra]) or None

    qty = None
    if buf.num is not None and buf.unit:
        qty = Qty(buf.num, buf.unit)
    elif buf.num is not None:
        qty = Qty(buf.num, "pc")
    elif buf.unit:
        qty = Qty(1.0, buf.unit)
    items.append(ParsedItem(
        name=name.strip().lower(), raw=" ".join(buf.raw), brand=buf.brand,
        qty=qty, size_hint=buf.size, variant=variant,
    ))


def parse(text: str) -> list[ParsedItem]:
    items: list[ParsedItem] = []
    for segment in re.split(r"[,;\n]+", _normalize(text)):
        toks = _classify(_tokenize(segment))
        buf = _Buf()
        for typ, val, surface in toks:
            if typ == "SPLIT":
                if buf.has_name():
                    _flush(buf, items)
                    buf = _Buf()
                continue
            if typ == "FILL":
                continue
            if typ == "PAUNE":
                if buf.has_name() and buf.has_qty():
                    _flush(buf, items)
                    buf = _Buf()
                buf.paune = True
                buf.raw.append(surface)
                continue
            if typ == "NUM":
                if buf.has_name() and buf.num is not None:
                    _flush(buf, items)
                    buf = _Buf()
                elif buf.has_name() and buf.num is None and not buf.qty_after_name and buf.unit is None:
                    buf.qty_after_name = True        # "pyaaz do kilo"
                if buf.num is None:
                    v = float(val)
                    buf.num = v - 0.25 if buf.paune else v
                    buf.paune = False
                buf.raw.append(surface)
                continue
            if typ == "UNIT":
                if buf.unit and buf.has_name():
                    _flush(buf, items)
                    buf = _Buf()
                if buf.unit is None:
                    buf.unit = str(val)
                buf.raw.append(surface)
                continue
            # name-ish tokens: ITEM BRAND LINE VARIANT WORD SIZE
            if buf.qty_after_name and buf.has_qty() and typ in ("ITEM", "BRAND", "WORD", "LINE"):
                if not (buf.item or buf.brand or buf.line) and typ in ("ITEM", "BRAND", "LINE"):
                    # Only unknown words came before the quantity ("bhaiya do packet Amul"):
                    # treat them as noise and let the quantity belong to the known item.
                    buf.words = []
                    buf.qty_after_name = False
                else:
                    _flush(buf, items)               # "pyaaz do kilo | aloo teen kilo"
                    buf = _Buf()
            if typ == "ITEM":
                if buf.item and buf.item != val and not buf.qty_after_name:
                    # two different items with no separator: "doodh dahi"
                    _flush(buf, items)
                    buf = _Buf()
                buf.item = str(val)
            elif typ == "BRAND":
                buf.brand = str(val)
            elif typ == "LINE":
                if val:
                    buf.line = str(val)
                else:
                    buf.words.append(surface)
            elif typ == "VARIANT":
                if val:
                    buf.variant.append(str(val))
            elif typ == "SIZE":
                buf.size = str(val)
            elif typ == "WORD":
                buf.words.append(str(val))
            buf.raw.append(surface)
        _flush(buf, items)
    return items
