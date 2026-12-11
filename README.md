# Desi Cart

**How reliably can an AI build an Indian grocery cart from a mixed-language list, and where does it fail?**

Quick-commerce apps now take orders by voice and through AI assistants. What nobody publishes is how often the cart comes out wrong: the wrong product, the wrong pack size, or a confident pick where the system should have asked.

Desi Cart is a benchmark for that question, plus a reference agent to run it on.

- **A blind test set.** 120 grocery lists (219 items) in mixed Hindi, Telugu, Kannada, Tamil and English, written separately from the code and never used to tune it.
- **Metrics that match what a shopper cares about.** Right product, right amount, how often the system asks, and **confident-wrong**: wrong, and it did not ask.
- **A harness that compares systems on identical inputs.** Search results are recorded once and replayed, so every system sees the same catalogue.

## Results so far

Only rows that have been run are filled in. Nothing here is estimated.

**Reading the list** (blind test, 120 lists):

| system | item F1 | quantity | brand | whole list exact |
|---|---|---|---|---|
| Rule-based parser | 0.802 | 0.866 | 0.973 | 0.483 |
| LLM parser (Claude Haiku 5.5) | 0.941 | 0.981 | 0.990 | 0.858 |
| LLM correcting the rule parser (Claude Haiku 5.5) | 0.968 | 0.991 | 0.986 | 0.908 |
| Open model, run locally | not run yet | | | |

The Claude rows were run through the Claude Code CLI (`--provider claude-cli`), at a median of about 4.8 s per list; the rule parser is instant. Giving the model the rule parser's draft beats the model alone, most clearly on lists with pack-size hints (0.91 vs 0.64 exact) and the hardest lists (0.82 vs 0.68).

The rule parser scores 0.982 item F1 on the lists it was built on and 0.802 on the blind set. That gap is the first finding: a lexicon overfits what it has seen. It fails on typos ("tamatr", "dhoodh"), "n" for "and", corrections mid-list ("nahi nahi, 2 kilo") and regional words.

**Building the cart** (right product and right amount, per line):

| system | status |
|---|---|
| Take the top search result | not run on the live catalogue yet |
| Fuzzy name match only | not run on the live catalogue yet |
| Desi Cart matcher, with one signal removed at a time | not run on the live catalogue yet |
| Desi Cart matcher + LLM re-rank | not run on the live catalogue yet |

The harness has been checked end to end on an invented offline catalogue (`bench/results/cart_mock_test.md`). Those numbers show that the evaluator works. They are not accuracy claims about any real catalogue, so they are not reported here.

## The reference agent

Say your grocery list the way you'd tell the kirana bhaiya, and get an Instamart cart.

> "bhaiya do packet Amul Taaza, aadha kilo pyaaz, 1 dozen ande aur Maggi ka bada wala"
> → Amul Taaza 500 ml × 2, Onion 500 g × 1, Eggs 6 pcs × 2, Maggi Pack of 8 × 1

Voice, typed text, or a photo of a handwritten list. It builds the cart and stops. You review and pay in the Swiggy app.

Built on [Swiggy Builders Club](https://mcp.swiggy.com/builders/) (Instamart MCP server).

## Why this is harder than it looks

- **Code-mixed quantities.** "aadha kilo", "pav kilo adrak", "paune do kilo", "ara kilo kandi pappu", "rendu packets paalu".
- **Look-alike products.** Search "onion" and the top result can be a promoted Onion Rings snack. "Sugar" returns sugar-coated cereal. "Tea" returns ginger tea bags.
- **Pack math.** "2 litre doodh" is 1 L × 2, not one 500 ml pack. "1 dozen ande" is two 6-packs or one 12-pack, whichever is cheaper.
- **Knowing when to ask.** A wrong item the agent was sure about is worse than a question.

## Quick start (offline, 1 minute)

```bash
git clone <this repo> && cd desi-cart
python -m venv .venv && source .venv/bin/activate
pip install -e ".[ui,dev]"
pytest -q                                   # 27 tests
desicart plan "aadha kilo pyaaz, 2 litre doodh, Maggi ka bada wala" --mock
streamlit run app.py                        # opens in demo mode: invented catalogue, rule parser
```

The app starts in demo mode by default. Demo mode cannot reach Swiggy and uses no API keys, which is also how the hosted demo runs.

## Live with your Swiggy account

```bash
cp .env.example .env                        # add ANTHROPIC_API_KEY (and SARVAM_API_KEY for voice); keeps DESICART_ENABLE_LIVE=1
desicart login                              # opens Swiggy's page; you enter phone + OTP there
desicart tools                              # confirms the live tool list
desicart addresses                          # copy an address id
desicart plan "do packet Nandini haalu, ara kilo ullipayalu" --address-id <id> --parser llm+hints
desicart cart "..." --address-id <id>       # asks before touching your cart
streamlit run app.py                        # with DESICART_ENABLE_LIVE=1, pick "Live Swiggy Instamart"
```

**No API keys? Use open models.** Set `DESICART_LLM_PROVIDER=local` to send parsing, photo reading and re-rank to any OpenAI-compatible server; the default is [Ollama](https://ollama.com) on this machine with `gemma3:4b` (`ollama pull gemma3:4b`). Set `DESICART_ASR_PROVIDER=whisper` for open-source Whisper on your CPU (`pip install -e ".[whisper]"`). See `.env.example`.

Login runs OAuth 2.1 with PKCE against `http://localhost:8765/callback` (localhost is allowed for development without approval). Tokens are kept in `~/.desicart/tokens.json` with file mode 600. Your phone number and OTP are typed on Swiggy's page and never pass through this code.

**Checkout is blocked in code.** `SafeInstamart` only allows `get_addresses`, `search_products`, `your_go_to_items`, `get_cart`, `update_cart` and `clear_cart`. There is no flag to turn that off. Swiggy orders placed through MCP cannot be cancelled, so the agent never places one.

## How it works

```
voice ──ASR (Sarvam / Whisper)──┐
text ───────────────────────────┼──► parse ──► for each item: retrieve ──► score ──► (LLM re-rank) ──► ask or pick ──► update_cart
photo ──vision LLM──────────────┘    rules | llm | llm+hints      search_products      name, brand,                       (merged with
                                                                  + go-to items        size fit, go-to                     existing cart)
```

**Parse.** Three interchangeable parsers, compared in the benchmark:
- `rules`: a lexicon of numbers, fractions, units and item words in five languages. Free, instant, explainable.
- `llm`: the model parses with a short prompt and two examples.
- `llm+hints`: the model gets the rule parser's draft and fixes it.

**Score.** Each variation returned by search gets four signals, each 0 to 1:
- `name`: does the title match the item's head noun ("oil" in "cooking oil"), with a penalty for product-type words the user didn't say ("rings", "chips", "ketchup", "bags", "powder").
- `brand`: matches the brand said, or neutral.
- `size`: how close packs × pack size gets to the request. Never noticeably under-buys.
- `goto`: the user has bought it before (`your_go_to_items`).

Weighted sum, ties broken by cheaper line total. Low name match, low total or out of stock means **ask instead of guess**. Optional LLM re-rank sees the top 6.

## Benchmark

Everything is reproducible from `bench/`.

| set | what it is | lists | items |
|---|---|---|---|
| `dev.jsonl` | Written alongside the lexicon. The rule parser has effectively seen it. | 129 | 220 |
| `test_blind.jsonl` | Written separately, by an author with no access to the code. **Report this one.** | 120 | 219 |
| `mine.jsonl` | Your own typed or transcribed lists. Add at least 30. | - | - |

### Parse accuracy

```bash
python -m bench.eval_parse --split test          # rules only, free
python -m bench.eval_parse --split test --llm    # adds llm and llm+hints
```

Results so far (add `--provider claude-cli` to use a Claude login instead of an API key, or `--provider local` for an open model):

| set | system | item F1 | qty acc | brand acc | whole list exact |
|---|---|---|---|---|---|
| dev (seen) | rules | 0.982 | 0.950 | 0.995 | 0.915 |
| **blind test** | **rules** | **0.802** | **0.866** | **0.973** | **0.483** |
| blind test | llm (Claude Haiku 5.5) | 0.941 | 0.981 | 0.990 | 0.858 |
| blind test | llm+hints (Claude Haiku 5.5) | 0.968 | 0.991 | 0.986 | 0.908 |

The gap is the point: the lexicon overfits what it was built on. Blind failures are typos ("tamatr", "dhoodh"), "n" for "and", corrections ("nahi nahi, 2 kilo"), and regional words it has never seen. The blind set is not used to tune the parser; if you change the parser because of its errors, write a fresh blind set before reporting.

### Cart accuracy

```bash
python -m bench.label_skus --split test           # live: you mark acceptable products (~1 hour)
python -m bench.eval_match --split test           # replays recorded searches, all ablations
python -m bench.eval_match --split test --rerank  # + LLM re-rank
```

Reports per line: right product, right amount, both, how often it asked, and **confident-wrong** (wrong and did not ask). Ablations drop one signal at a time and compare against two naive baselines: fuzzy name match only, and "take Swiggy's top search result".

Search responses for your benchmark queries are recorded once (`bench/cache/`) so every ablation sees identical results. If nothing acceptable exists for an item, asking counts as correct.

`--mock` runs the same harness on the invented offline catalogue. Those numbers only check that the evaluator works; they are not accuracy claims.

These evaluations measure this agent's accuracy, not Swiggy's search. Only your own benchmark queries are stored, a few hundred at most.

## Repo map

```
desicart/
  lexicon.py       numbers, fractions, units, item words (hi, te, kn, ta, en)
  parse_rules.py   deterministic parser
  parse_llm.py     LLM parser, rule-hint mode, photo-of-list mode
  asr.py           speech to text (Sarvam default, OpenAI optional)
  matcher.py       retrieval, scoring, LLM re-rank, ask-or-pick
  units.py         pack sizes and pack math
  agent.py         pipeline + merge-safe update_cart
  swiggy/          OAuth, minimal MCP client, checkout guard, mock, record/replay
  cli.py
app.py             Streamlit demo
bench/             datasets, metrics, labelling tool, evaluators, results/
tests/
```

## Config

See `.env.example`. Defaults: Anthropic `claude-haiku-5-5` for parsing (set `DESICART_LLM_MODEL` to change), Sarvam for speech, Koramangala coordinates when no address is selected.

## Known limits

- One user's history for the go-to prior, so that signal is tested on a single account.
- Instamart's catalogue and stock change by area and hour; recorded searches keep evals fixed but go stale.
- The Telugu, Kannada and Tamil lists should be reviewed by native speakers.
- Sarvam's model names change; set `DESICART_ASR_MODEL` if the default is retired.

## Credits

Item pictures in the app are from Microsoft's [Fluent Emoji](https://github.com/microsoft/fluentui-emoji) (MIT licence), loaded from jsDelivr. The typeface is Plus Jakarta Sans, loaded from Google Fonts.
