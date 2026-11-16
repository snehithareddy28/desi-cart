"""LLM parser for code-mixed grocery lists (text or a photo of a handwritten list).

`hints=True` passes the rule parser's output as a draft the model can fix.
That is one of the benchmark ablations.
"""

from __future__ import annotations

import json

from . import parse_rules
from .llm import LLM
from .models import ParsedItem

UNITS = ["kg", "g", "l", "ml", "pack", "pc", "bottle", "box", "jar", "can", "bag", "bunch", "dozen"]

SCHEMA = {
    "type": "object",
    "properties": {
        "transcript": {"type": "string", "description": "Only for images: the list as written."},
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "raw": {"type": "string", "description": "The exact words for this item."},
                    "name": {"type": "string", "description": "Generic English grocery term, lowercase, singular (onion, toned milk, toor dal)."},
                    "brand": {"type": ["string", "null"]},
                    "qty_value": {"type": ["number", "null"]},
                    "qty_unit": {"type": ["string", "null"], "enum": UNITS + [None]},
                    "size_hint": {"type": ["string", "null"], "enum": ["small", "medium", "large", None]},
                    "variant": {"type": ["string", "null"], "description": "Type words like toned, brown, low fat."},
                },
                "required": ["raw", "name", "brand", "qty_value", "qty_unit", "size_hint", "variant"],
            },
        },
    },
    "required": ["items"],
}

SYSTEM = """You turn Indian grocery shopping lists into structured items.
Lists are spoken or written in romanized, code-mixed Hindi, English, Telugu, Kannada or Tamil, often mixed in one sentence.

Rules:
- One entry per distinct product. Ignore filler words (chahiye, lena, aur, bhi, please, kavali, beku, venum).
- name: generic English grocery term, lowercase, singular, as a shopper would search it: "onion", "toned milk", "toor dal", "coriander leaves", "eggs", "atta". Translate regional words (pyaaz/ullipaya/eerulli/vengayam = onion; doodh/paalu/haalu/paal = milk).
- brand: only if a brand is said (Amul, Nandini, Aashirvaad, Maggi...). Do not invent one.
  If a product line implies the type, put it in name ("Amul Taaza" = brand Amul, name "toned milk"; "Maggi" = brand Maggi, name "noodles").
- Quantities: aadha/ara/ardha/arai = 0.5, pav/paavu/kaal = 0.25 (pav kilo = 0.25 kg), sawa = 1.25, dedh = 1.5, dhai = 2.5, paune do = 1.75, darjan = dozen.
  Counts: ek/oka/ondu/onnu = 1, do/rendu/eradu = 2, teen/moodu/mooru/moonu = 3, char/naalugu/naalku/naalu = 4, paanch/aidu/anju = 5.
  qty_unit is one of: kg g l ml pack pc bottle box jar can bag bunch dozen.
  "2 packet" -> 2 pack. "3 nimbu" -> 3 pc. "1 dozen anda" -> 1 dozen. "500g paneer" -> 500 g. No quantity said -> null.
- size_hint: bada/badi/pedda/dodda/big/family = large; chota/chinna/chikka/small = small. Else null.
- Keep the order the user said them in."""

FEWSHOT = """Example
Input: do packet Amul Taaza, aadha kilo pyaaz aur Maggi ka bada wala
Output items:
[{"raw":"do packet Amul Taaza","name":"toned milk","brand":"Amul","qty_value":2,"qty_unit":"pack","size_hint":null,"variant":"toned"},
 {"raw":"aadha kilo pyaaz","name":"onion","brand":null,"qty_value":0.5,"qty_unit":"kg","size_hint":null,"variant":null},
 {"raw":"Maggi ka bada wala","name":"noodles","brand":"Maggi","qty_value":null,"qty_unit":null,"size_hint":"large","variant":null}]

Input: rendu litres paalu, ara kilo kandi pappu
Output items:
[{"raw":"rendu litres paalu","name":"milk","brand":null,"qty_value":2,"qty_unit":"l","size_hint":null,"variant":null},
 {"raw":"ara kilo kandi pappu","name":"toor dal","brand":null,"qty_value":0.5,"qty_unit":"kg","size_hint":null,"variant":null}]"""


def _to_items(data: dict) -> list[ParsedItem]:
    items = []
    for d in data.get("items") or []:
        qty = None
        if d.get("qty_value") is not None:
            qty = {"value": d["qty_value"], "unit": d.get("qty_unit") or "pc"}
        elif d.get("qty_unit"):
            qty = {"value": 1, "unit": d["qty_unit"]}
        items.append(ParsedItem.from_dict({**d, "qty": qty}))
    return [i for i in items if i.name]


def parse(text: str, llm: LLM | None = None, hints: bool = False) -> tuple[list[ParsedItem], dict]:
    llm = llm or LLM()
    user = f"{FEWSHOT}\n\nNow parse this list.\nInput: {text}"
    if hints:
        draft = [i.to_dict() for i in parse_rules.parse(text)]
        for d in draft:
            d.pop("raw", None)
        user += ("\n\nA rule-based parser produced this draft. It is usually right about numbers "
                 "and regional words but can split or merge items wrongly. Fix it where needed:\n"
                 + json.dumps(draft, ensure_ascii=False))
    res = llm.json(SYSTEM, user, SCHEMA)
    meta = {"latency_s": res.latency_s, "input_tokens": res.input_tokens, "output_tokens": res.output_tokens}
    return _to_items(res.data), meta


def parse_image(image: bytes, mime: str = "image/jpeg", llm: LLM | None = None) -> tuple[list[ParsedItem], dict]:
    """Photo of a handwritten or printed list -> items. Also returns the transcript."""
    llm = llm or LLM()
    user = (f"{FEWSHOT}\n\nThe image is a photo of a shopping list, possibly handwritten, possibly in "
            "Hindi (Devanagari), Telugu, Kannada, Tamil script or romanized. First write the list as you "
            "read it in `transcript`, then parse it into items. Skip crossed-out lines.")
    res = llm.json(SYSTEM, user, SCHEMA, image=image, image_mime=mime)
    meta = {"latency_s": res.latency_s, "transcript": res.data.get("transcript", ""),
            "input_tokens": res.input_tokens, "output_tokens": res.output_tokens}
    return _to_items(res.data), meta
