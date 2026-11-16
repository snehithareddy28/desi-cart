"""Parse benchmark: rules vs LLM vs LLM with rule hints.

    python -m bench.eval_parse                      # rules only on the blind test set (free, offline)
    python -m bench.eval_parse --llm                # + LLM and LLM+hints (needs ANTHROPIC_API_KEY)
    python -m bench.eval_parse --split dev          # dev set (rules have seen it: not a fair score)
    python -m bench.eval_parse --split mine --llm   # your own recorded/typed lists

Writes bench/results/parse_<split>_<system>.json and parse_<split>_summary.md.
"""

from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bench.metrics import score
from desicart import parse_rules

ROOT = Path(__file__).parent
SPLITS = {"dev": ROOT / "dev.jsonl", "test": ROOT / "test_blind.jsonl", "mine": ROOT / "mine.jsonl"}
RESULTS = ROOT / "results"

SLICES = ["all", "hi", "te", "kn", "ta", "en", "fraction", "brand", "size_hint", "postfix_qty",
          "no_sep", "dozen", "hard"]


def load(split: str = "test") -> list[dict]:
    path = SPLITS.get(split, Path(split))
    return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]


def run_system(name: str, rows: list[dict], fn, workers: int = 1, split: str = "test") -> dict:
    t0 = time.perf_counter()
    preds, lat, toks = {}, [], 0

    def one(row):
        t = time.perf_counter()
        try:
            out = fn(row["text"])
        except Exception as e:  # keep going, count as empty
            print(f"  ! {row['id']}: {e}")
            out = ([], {})
        items, meta = out if isinstance(out, tuple) else (out, {})
        return row["id"], items, time.perf_counter() - t, meta

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for rid, items, dt, meta in ex.map(one, rows):
            preds[rid] = items
            lat.append(dt)
            toks += int(meta.get("input_tokens", 0)) + int(meta.get("output_tokens", 0))
    res = score(rows, preds)
    lat.sort()
    res["system"] = name
    res["latency_p50_s"] = round(lat[len(lat) // 2], 4)
    res["latency_p95_s"] = round(lat[int(len(lat) * 0.95) - 1], 4)
    res["tokens_total"] = toks
    res["wall_s"] = round(time.perf_counter() - t0, 1)
    res["predictions"] = {k: [i.to_dict() for i in v] for k, v in preds.items()}
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"parse_{split}_{name}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    return res


def table(results: list[dict], metric: str = "exact") -> str:
    head = "| system | " + " | ".join(SLICES) + " |"
    sep = "|---" * (len(SLICES) + 1) + "|"
    lines = [head, sep]
    for r in results:
        m = r["metrics"]
        cells = [f"{m[s][metric]:.2f}" if s in m else "-" for s in SLICES]
        lines.append(f"| {r['system']} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def summary(results: list[dict]) -> str:
    lines = ["| system | item F1 | qty acc | brand acc | size acc | exact list | p50 latency | tokens |",
             "|---|---|---|---|---|---|---|---|"]
    for r in results:
        a = r["metrics"]["all"]
        lines.append(f"| {r['system']} | {a['item_f1']:.3f} | {a['qty_acc']:.3f} | {a['brand_acc']:.3f} | "
                     f"{a['size_acc']:.3f} | {a['exact']:.3f} | {r['latency_p50_s'] * 1000:.0f} ms | {r['tokens_total']} |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", action="store_true")
    ap.add_argument("--provider", default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--split", default="test", help="dev | test | mine | path.jsonl")
    args = ap.parse_args()
    rows = load(args.split)
    print(f"[{args.split}] {len(rows)} utterances, {sum(len(r['items']) for r in rows)} gold items")
    results = [run_system("rules", rows, parse_rules.parse, split=args.split)]
    if args.llm:
        from desicart import parse_llm
        from desicart.llm import LLM

        llm = LLM(args.provider, args.model)
        tag = llm.model.replace("/", "_")
        results.append(run_system(f"llm[{tag}]", rows, lambda t: parse_llm.parse(t, llm), args.workers, args.split))
        results.append(run_system(f"llm+hints[{tag}]", rows, lambda t: parse_llm.parse(t, llm, hints=True), args.workers, args.split))
    md = [f"## Parse benchmark ({args.split}, {len(rows)} lists)", "", summary(results), "", "Exact-list accuracy by slice:", "", table(results)]
    text = "\n".join(md)
    print("\n" + text)
    (RESULTS / f"parse_{args.split}_summary.md").write_text(text + "\n")


if __name__ == "__main__":
    main()
