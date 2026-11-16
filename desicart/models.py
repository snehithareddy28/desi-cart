"""Plain data types shared across the pipeline."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

# Base units: mass in grams, volume in millilitres, everything else is a count.
MASS = {"kg": 1000.0, "g": 1.0}
VOLUME = {"l": 1000.0, "ml": 1.0}


@dataclass
class Qty:
    """A requested or packaged quantity, e.g. 0.5 kg, 2 pack, 12 pc."""

    value: float
    unit: str  # kg g l ml pack pc bottle box jar can bag tray bunch dozen

    def base(self) -> tuple[str, float]:
        """(kind, amount): ('mass', grams) | ('volume', ml) | ('packs', n) | ('pieces', n)."""
        u = self.unit
        if u in MASS:
            return "mass", self.value * MASS[u]
        if u in VOLUME:
            return "volume", self.value * VOLUME[u]
        if u == "dozen":
            return "pieces", self.value * 12
        if u == "pc":
            return "pieces", self.value
        return "packs", self.value

    def __str__(self) -> str:
        v = int(self.value) if float(self.value).is_integer() else self.value
        return f"{v} {self.unit}"

    @staticmethod
    def from_dict(d: dict | None) -> "Qty | None":
        if not d or d.get("value") in (None, ""):
            return None
        return Qty(float(d["value"]), str(d.get("unit") or "pc").lower())


@dataclass
class ParsedItem:
    """One line of the shopping list after parsing."""

    name: str                       # generic English grocery term, e.g. "onion"
    raw: str = ""                   # the words the user actually said
    brand: str | None = None
    qty: Qty | None = None          # None means "one of the default pack"
    size_hint: str | None = None    # small | medium | large
    variant: str | None = None      # e.g. "toned", "brown", "low fat"

    def query(self) -> str:
        parts = [self.brand or "", self.variant or "", self.name]
        return " ".join(p for p in parts if p).strip()

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["qty"] = asdict(self.qty) if self.qty else None
        return d

    @staticmethod
    def from_dict(d: dict) -> "ParsedItem":
        return ParsedItem(
            name=str(d.get("name") or "").strip().lower(),
            raw=d.get("raw") or "",
            brand=d.get("brand") or None,
            qty=Qty.from_dict(d.get("qty")),
            size_hint=d.get("size_hint") or None,
            variant=d.get("variant") or None,
        )


@dataclass
class Candidate:
    """One purchasable variation returned by search_products / your_go_to_items."""

    product_id: str
    spin_id: str
    sku_id: str
    name: str
    brand: str
    quantity_desc: str
    mrp: float
    price: float
    in_stock: bool
    promoted: bool = False
    pack: Qty | None = None
    from_go_to: bool = False
    scores: dict[str, float] = field(default_factory=dict)
    total: float = 0.0
    packs: int = 1
    rank: int = 0          # position in retrieval order (search ranking)

    def label(self) -> str:
        return f"{self.name} ({self.quantity_desc}) Rs {self.price:g}"


@dataclass
class Match:
    item: ParsedItem
    candidates: list[Candidate]
    chosen: Candidate | None
    packs: int
    confidence: float
    needs_clarification: bool
    reason: str = ""

    def line_total(self) -> float:
        return (self.chosen.price * self.packs) if self.chosen else 0.0
