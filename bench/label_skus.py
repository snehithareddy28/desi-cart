"""Label which Instamart products are correct for each benchmark item (live, run on your machine).

    python -m bench.label_skus --split test

For every distinct (item, brand) in the split it runs the same searches the matcher
would, shows the products found, and you type the numbers of every product that
would be an acceptable pick (e.g. "1,3"). Enter = skip, x = none acceptable.

Labels go to bench/gold_products.jsonl. Search responses are recorded to
bench/cache/search.jsonl so evals replay identical results across ablations.
Only your benchmark queries are stored, a few hundred at most.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from bench.eval_parse import load
from desicart.config import settings
from desicart.matcher import Matcher, candidates_from
from desicart.models import ParsedItem
from desicart.swiggy.client import LiveInstamart, ReplayInstamart, SafeInstamart

ROOT = Path(__file__).parent
GOLD = ROOT / "gold_products.jsonl"
CACHE = ROOT / "cache" / "search.jsonl"


def item_key(item: ParsedItem) -> str:
    return f"{item.name}|{(item.brand or '').lower()}"


def load_gold() -> dict[str, dict]:
    if not GOLD.exists():
        return {}
    return {r["key"]: r for r in (json.loads(l) for l in GOLD.read_text().splitlines() if l.strip())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test")
    ap.add_argument("--address-id", default=None, help="Use a saved address instead of guest lat/lng")
    args = ap.parse_args()

    client = SafeInstamart(ReplayInstamart(CACHE, LiveInstamart(), mode="record"))
    m = Matcher(client, address_id=args.address_id, lat=settings.lat, lng=settings.lng)
    gold = load_gold()
    todo: dict[str, ParsedItem] = {}
    for row in load(args.split):
        for g in row["items"]:
            it = ParsedItem.from_dict(g)
            k = item_key(it)
            if k not in gold and k not in todo:
                todo[k] = it
    print(f"{len(todo)} items to label ({len(gold)} already done). Ctrl+C to stop; progress is saved.\n")

    for k, it in todo.items():
        queries = [it.query()] + ([it.name] if it.brand else [])
        seen, products = set(), []
        for q in queries:
            data = client.call("search_products", {"query": q, **m._loc()})
            for p in (data.get("products") or []) + (data.get("similarProducts") or []):
                pid = p.get("productId")
                if pid not in seen:
                    seen.add(pid)
                    products.append(p)
        print(f"== {it.query()}  (from: {k})")
        for i, p in enumerate(products[:15], 1):
            sizes = ", ".join(v.get("quantityDescription", "") for v in p.get("variations", [])[:4])
            promo = " [ad]" if p.get("isPromoted") else ""
            print(f"  {i:2d}. {p.get('displayName')}  ({p.get('brand')})  [{sizes}]{promo}")
        ans = input("acceptable #s (e.g. 1,3), Enter=skip, x=none: ").strip().lower()
        if not ans:
            continue
        picks = [] if ans == "x" else [products[int(s) - 1] for s in ans.replace(" ", "").split(",") if s.isdigit()
                                         and 0 < int(s) <= len(products)]
        rec = {"key": k, "query": it.query(),
               "accept_product_ids": [p["productId"] for p in picks],
               "accept_names": [p.get("displayName") for p in picks],
               "accept_spin_ids": [c.spin_id for c in candidates_from(picks)]}
        with GOLD.open("a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print()


if __name__ == "__main__":
    main()
