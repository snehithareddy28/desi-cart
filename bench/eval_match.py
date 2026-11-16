"""Cart-level benchmark: does the agent put the right product, in the right amount, in the cart?

    python -m bench.eval_match --mock                 # offline, invented catalogue (tests the harness)
    python -m bench.eval_match --split test           # replay your recorded live searches + your labels
    python -m bench.eval_match --split test --record  # fetch any missing searches live first
    python -m bench.eval_match --split test --rerank  # include the LLM re-rank ablation
    python -m bench.eval_match --split test --embed   # include multilingual-e5 embeddings

Two views:
  matcher   items come from the gold parse, so only retrieval + ranking is tested
  e2e       items come from a parser (rules, or llm with --parser llm)

Metrics per item line:
  product_acc     chosen product is one you labelled acceptable (or, if none is, the agent asked)
  product_acc@3   an acceptable product is among the top 3 distinct products shown
  amount_acc      packs x pack size is within 20% of what was asked (or the right count)
  line_acc        both
  ask_rate        share of lines the agent asked about instead of guessing
  confident_wrong wrong line that the agent did NOT flag (the costly failure)
"""

from __future__ import annotations

import argparse
import json
from dataclasses import replace
from pathlib import Path

from bench.eval_parse import load
from bench.label_skus import CACHE, item_key, load_gold
from bench.metrics import align, brand_equal, same_item
from desicart import parse_rules
from desicart.config import settings
from desicart.matcher import MatchConfig, Matcher
from desicart.models import Match, ParsedItem, Qty
from desicart.swiggy.client import ReplayInstamart, SafeInstamart

RESULTS = Path(__file__).parent / "results"

ABLATIONS = [
    MatchConfig(label="full"),
    MatchConfig(label="-goto", use_goto=False),
    MatchConfig(label="-size", use_size=False),
    MatchConfig(label="-typeword", use_typeword_penalty=False),
    MatchConfig(label="-fallback", use_fallback_query=False),
    # Naive baselines: never ask, so their errors all count as confident-wrong.
    MatchConfig(label="fuzzy-name-only", use_goto=False, use_size=False, use_typeword_penalty=False,
                w_brand=0.0, allow_ask=False),
    MatchConfig(label="search-top1", use_goto=False, use_size=False, use_typeword_penalty=False,
                use_fallback_query=False, w_name=0.0, w_brand=0.0, allow_ask=False, tiebreak="search"),
]


def amount_ok(item: ParsedItem, m: Match) -> bool:
    c = m.chosen
    if c is None:
        return False
    if item.qty is None:
        return m.packs == 1
    kind, want = item.qty.base()
    if kind == "packs":
        return m.packs == round(want)
    if c.pack is None:
        return kind == "pieces" and m.packs == round(want)
    pkind, have = c.pack.base()
    if kind == "pieces" and pkind != "pieces":
        return m.packs == round(want)
    if pkind != kind:
        from desicart.units import approx_mass
        am = approx_mass(c.quantity_desc)
        if am and kind == "mass":
            have = am
        else:
            return False
    got = m.packs * have
    if abs(got - want) <= 0.2 * want:
        return True
    # Smallest purchase that covers the ask (4 eggs -> one 6-pack): fewest packs, and this
    # variation is the product's smallest size or within 1.5x of the ask.
    covers = got >= want and (m.packs - 1) * have < want
    sizes = [x.pack.base()[1] for x in m.candidates if x.product_id == c.product_id and x.pack
             and x.pack.base()[0] == pkind]
    smallest = not sizes or have <= min(sizes)
    return covers and (smallest or got <= 1.5 * want)


def top_products(m: Match, k: int) -> set[str]:
    """The first k distinct products in the ranking (sizes of one product count once)."""
    ids: list[str] = []
    if m.chosen:
        ids.append(m.chosen.product_id)
    for c in m.candidates:
        if len(ids) >= k:
            break
        if c.product_id not in ids:
            ids.append(c.product_id)
    return set(ids[:k])


def mock_gold():
    """Acceptable products in the mock = same canonical item (+ brand if one was said)."""
    from desicart.swiggy.mock import CATALOG

    def accept(item: ParsedItem) -> set[str]:
        ok = set()
        for p in CATALOG:
            if p["_canon"] and same_item(item.name, p["_canon"]):
                if not item.brand or brand_equal(item.brand, p["brand"]) or item.brand.lower() in p["displayName"].lower():
                    ok.add(p["productId"])
        return ok
    return accept


def evaluate(rows, client, cfg: MatchConfig, accept, parser=None, llm=None, address_id=None) -> dict:
    m = Matcher(client, cfg, llm=llm, address_id=address_id, lat=settings.lat, lng=settings.lng)
    n = prod = prod3 = amt = line = asked = conf_wrong = labelled = searches = 0
    utt_ok = 0
    errors = []
    for row in rows:
        gold = [ParsedItem.from_dict(g) for g in row["items"]]
        items = gold if parser is None else parser(row["text"])
        pairs = align(gold, items) if parser is not None else [(g, g) for g in gold]
        all_ok = True
        for g, p in pairs:
            if g is None:            # extra item invented by the parser
                all_ok = False
                continue
            ok_ids = accept(g)
            if ok_ids is None:       # not labelled yet
                continue
            abstain_ok = not ok_ids  # nothing acceptable exists: the right move is to ask
            labelled += 1
            if p is None:            # parser missed it
                n += 1
                all_ok = False
                continue
            match, ret = m.match(p)
            searches += ret.calls
            n += 1
            if abstain_ok:
                pr = am = pr3 = bool(match.chosen is None or match.needs_clarification)
            else:
                pr = bool(match.chosen and match.chosen.product_id in ok_ids)
                am = amount_ok(g, match) if pr else False
                pr3 = bool(top_products(match, 3) & ok_ids)
            prod += pr
            prod3 += pr3
            amt += am
            line += pr and am
            asked += match.needs_clarification
            if not (pr and am):
                all_ok = False
                if not match.needs_clarification:
                    conf_wrong += 1
                errors.append({"id": row["id"], "text": row["text"], "item": g.to_dict(),
                               "chosen": match.chosen.label() if match.chosen else None,
                               "packs": match.packs, "asked": match.needs_clarification,
                               "scores": match.chosen.scores if match.chosen else None,
                               "top": [c.label() for c in match.candidates[:3]]})
        utt_ok += all_ok
    d = max(1, n)
    return {"config": cfg.label, "lines": n, "product_acc": round(prod / d, 3),
            "product_acc@3": round(prod3 / d, 3), "amount_acc": round(amt / d, 3),
            "line_acc": round(line / d, 3), "ask_rate": round(asked / d, 3),
            "confident_wrong": round(conf_wrong / d, 3), "list_acc": round(utt_ok / max(1, len(rows)), 3),
            "searches_per_line": round(searches / d, 2), "errors": errors}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test")
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--record", action="store_true", help="fetch missing searches live (needs login)")
    ap.add_argument("--rerank", action="store_true")
    ap.add_argument("--embed", action="store_true", help="add multilingual-e5 configs (needs the [embed] extra)")
    ap.add_argument("--parser", default="rules", choices=["rules", "llm", "llm+hints"])
    ap.add_argument("--address-id", default=None)
    args = ap.parse_args()
    rows = load(args.split)

    llm = None
    if args.rerank or args.parser != "rules":
        from desicart.llm import LLM
        llm = LLM()

    if args.mock:
        from desicart.swiggy.mock import MockInstamart
        client = SafeInstamart(MockInstamart())
        acc = mock_gold()
        accept = lambda it: acc(it)  # noqa: E731
        name = "mock"
    else:
        live = None
        if args.record:
            from desicart.swiggy.client import LiveInstamart
            live = LiveInstamart()
        client = SafeInstamart(ReplayInstamart(CACHE, live, mode="record" if args.record else "replay"))
        gold = load_gold()
        accept = lambda it: (set(gold[item_key(it)]["accept_product_ids"]) if item_key(it) in gold else None)  # noqa: E731
        name = "live"

    if args.parser == "rules":
        parser = parse_rules.parse
    else:
        from desicart import parse_llm
        parser = lambda t: parse_llm.parse(t, llm, hints=args.parser == "llm+hints")[0]  # noqa: E731

    configs = list(ABLATIONS)
    if args.rerank:
        configs.insert(1, MatchConfig(label="full+llm-rerank", use_rerank=True))
    if args.embed:
        configs.insert(1, MatchConfig(label="full+embed", use_embed=True))
        # Embeddings alone, no rules: is the semantic model doing the work, or the rules?
        configs.append(MatchConfig(label="embed-only", use_embed=True, w_embed=1.0, use_goto=False, use_size=False,
                                   use_typeword_penalty=False, use_fallback_query=False, w_name=0.0, w_brand=0.0,
                                   allow_ask=False))

    results = []
    for cfg in configs:
        r = evaluate(rows, client, cfg, accept, parser=None, llm=llm, address_id=args.address_id)
        r["view"] = "matcher"
        results.append(r)
    e2e = evaluate(rows, client, configs[0], accept, parser=parser, llm=llm, address_id=args.address_id)
    e2e["view"] = f"e2e ({args.parser} parser)"
    results.append(e2e)

    lines = [f"## Cart benchmark ({name} catalogue, {args.split} split, {len(rows)} lists)", "",
             "| view | config | lines | product@1 | product@3 | amount | line | asked | confident-wrong | whole list "
             "| searches/line |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['view']} | {r['config']} | {r['lines']} | {r['product_acc']:.3f} | "
                     f"{r['product_acc@3']:.3f} | {r['amount_acc']:.3f} | "
                     f"{r['line_acc']:.3f} | {r['ask_rate']:.3f} | {r['confident_wrong']:.3f} | {r['list_acc']:.3f} | "
                     f"{r['searches_per_line']} |")
    text = "\n".join(lines)
    print(text)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"cart_{name}_{args.split}.md").write_text(text + "\n")
    (RESULTS / f"cart_{name}_{args.split}.json").write_text(json.dumps(results, indent=1, ensure_ascii=False))
    if not args.mock and results[0]["lines"] == 0:
        print("\nNo labelled lines yet. Run: python -m bench.label_skus --split", args.split)


if __name__ == "__main__":
    main()
