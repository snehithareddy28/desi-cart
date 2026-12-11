"""Desi Cart demo app.

    streamlit run app.py

Speak, type or photograph a code-mixed grocery list -> review the picks -> add to your
Instamart cart. Payment stays in the Swiggy app.
"""

from __future__ import annotations

import html
import os
import time

import pandas as pd
import streamlit as st

from desicart.agent import DesiCart
from desicart.matcher import MatchConfig, candidates_from
from desicart.swiggy.client import SafeInstamart

st.set_page_config(page_title="Desi Cart", page_icon="🛒", layout="centered")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:ital,wght@0,400;0,500;0,600;0,700;0,800;1,700&display=swap');
:root {
  --ink: light-dark(#1E2A22, #ECEFE9); --soft: light-dark(#5C6B61, #A3AFA6);
  --card: light-dark(#FFFFFF, #171D19); --line: light-dark(#E7DFCE, #2A332D);
  --green: light-dark(#0E7A43, #3CCB7F); --green-bg: light-dark(#E3F3E9, #163324);
  --amber: light-dark(#B86E00, #F0B24A); --amber-bg: light-dark(#FDF0D5, #3A2C10);
  --red: light-dark(#C2382B, #FF8A7A); --red-bg: light-dark(#FBE5E1, #3B1B17);
  --tint: light-dark(#F2EBDC, #1F2721);
}
.stApp, .stApp p, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp label, .stApp button, .stApp input,
.stApp textarea, .stApp table, .stApp [data-baseweb="select"] {font-family: 'Plus Jakarta Sans', system-ui, sans-serif;}
.block-container {padding-top: 2.4rem; max-width: 900px;}
.stApp h2, .stApp h3 {letter-spacing: -0.02em; font-weight: 800;}
.muted {color: var(--soft); font-size: .84rem; line-height: 1.5;}
.stApp button {border-radius: 12px; font-weight: 650;}
.stApp textarea {border-radius: 14px;}
.sect {font-size: 1.25rem; font-weight: 800; letter-spacing: -0.02em; margin: 1.6rem 0 .2rem;}
.sect small {display: block; font-size: .92rem; font-weight: 500; color: var(--soft); letter-spacing: 0; margin-top: 2px;}

/* hero */
.hero {display: grid; grid-template-columns: 1.25fr 1fr; gap: 28px; align-items: center; padding: 28px 30px;
       border-radius: 24px; background: linear-gradient(135deg, var(--green-bg), var(--amber-bg)); border: 1px solid var(--line);}
.eyebrow {display: inline-block; font-size: .72rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase;
          color: var(--green); background: var(--card); padding: 4px 10px; border-radius: 999px;}
.hero h1 {font-size: 2.35rem; line-height: 1.12; font-weight: 800; letter-spacing: -0.03em; margin: 12px 0 10px; padding: 0;}
.hero h1 em {color: var(--amber); font-style: italic;}
.hero p {color: var(--soft); font-size: 1rem; line-height: 1.55; margin: 0;}
.bubble {background: var(--card); border: 1px solid var(--line); border-radius: 18px 18px 18px 4px; padding: 12px 14px;
         font-style: italic; font-size: .95rem; box-shadow: 0 6px 18px rgba(0,0,0,.06);}
.arrow {text-align: center; font-size: 1.1rem; color: var(--soft); margin: 6px 0;}
.mini {display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px;}
.mini div {background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 10px 6px; text-align: center;
           font-size: .74rem; font-weight: 650; line-height: 1.3;}
.mini img {width: 44px; height: 44px; display: block; margin: 0 auto 4px;}
.mini span {display: block; font-weight: 500; color: var(--soft);}
@media (max-width: 760px) {.hero {grid-template-columns: 1fr; padding: 22px;} .hero h1 {font-size: 1.8rem;}}

/* plain search vs Desi Cart */
.vs {display: grid; grid-template-columns: .9fr 1fr 1fr; gap: 10px; align-items: stretch; margin-top: 10px;}
.vs .head {font-size: .72rem; font-weight: 700; letter-spacing: .07em; text-transform: uppercase; color: var(--soft); padding: 0 4px;}
.vs .say {display: flex; align-items: center; font-style: italic; font-weight: 600; padding: 0 4px;}
.vs .pick {display: flex; gap: 10px; align-items: center; background: var(--card); border: 1px solid var(--line);
           border-radius: 14px; padding: 9px 12px; font-size: .9rem; font-weight: 650; line-height: 1.3;}
.vs .pick.no {border-color: var(--red); background: var(--red-bg);}
.vs .pick.yes {border-color: var(--green); background: var(--green-bg);}
.vs .pick img {width: 38px; height: 38px; flex: none;}
.vs .pick span {display: block; font-weight: 500; font-size: .8rem; color: var(--soft);}
.vs .mark {margin-left: auto; font-weight: 800; font-size: 1.05rem;}
.vs .no .mark {color: var(--red);} .vs .yes .mark {color: var(--green);}
@media (max-width: 760px) {.vs {grid-template-columns: 1fr;} .vs .head {display: none;}}

/* three-step progress bar */
.steps {display: flex; gap: 8px; margin: 1.8rem 0 1rem;}
.steps div {flex: 1; padding: 10px 12px; border-radius: 12px; font-size: .88rem; font-weight: 650;
            border: 1px solid var(--line); color: var(--soft); background: var(--card);}
.steps div.on {color: var(--ink); border-color: var(--green); background: var(--green-bg);}
.steps div.done {color: var(--ink);}
.steps b {display: inline-block; width: 1.55em; height: 1.55em; line-height: 1.55em; text-align: center;
          border-radius: 50%; background: var(--tint); margin-right: 8px; font-size: .78rem;}
.steps div.on b, .steps div.done b {background: var(--green); color: var(--card);}

/* cart cards */
[class*="st-key-item"] {background: var(--card); border-color: var(--line) !important; border-radius: 18px !important;
                        box-shadow: 0 2px 10px rgba(0,0,0,.04);}
.tile {width: 60px; height: 60px; border-radius: 16px; background: var(--tint); display: flex; align-items: center;
       justify-content: center;}
.tile img {width: 42px; height: 42px;}
.pname {font-size: 1.04rem; font-weight: 700; line-height: 1.3;}
.pmeta {font-size: .9rem; color: var(--soft); margin-top: 2px;}
.said {font-size: .82rem; color: var(--soft); margin-top: 8px;}
.plain {font-size: .8rem; margin-top: 5px; color: var(--amber); font-weight: 600;}
.price {font-size: 1.1rem; font-weight: 800; text-align: right; padding-top: 2px;}
.mrp {text-align: right; font-size: .78rem; color: var(--soft); padding-bottom: 8px;}
.offp {color: var(--green); font-weight: 700;}
.pill {display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: .7rem; font-weight: 700;
       margin-left: 8px; vertical-align: 2px; letter-spacing: .01em;}
.ok {background: var(--green-bg); color: var(--green);}
.mid {background: var(--amber-bg); color: var(--amber);}
.ask {background: var(--red-bg); color: var(--red);}
.off {background: var(--tint); color: var(--soft);}

/* total bar stays in view while the items scroll */
div[data-testid="stLayoutWrapper"]:has(> .st-key-cartbar) {position: sticky; bottom: 0; z-index: 50; padding-bottom: 10px;}
.st-key-cartbar {padding: 14px 18px 16px; margin-top: 6px; border: 1px solid var(--line); border-radius: 18px;
                 background: var(--card); box-shadow: 0 -8px 24px rgba(0,0,0,.10);}
.total {font-size: 1.45rem; font-weight: 800; line-height: 1.2; letter-spacing: -0.02em;}
.total span {font-size: .84rem; font-weight: 500; color: var(--soft); margin-left: 6px; letter-spacing: 0;}
.saved {color: var(--green); font-size: .84rem; font-weight: 700;}
</style>""", unsafe_allow_html=True)

# Live Swiggy mode, speech and photo input are off unless DESICART_ENABLE_LIVE=1 is set.
# The hosted demo never sets it, so it cannot reach Swiggy or spend API credits.
PUBLIC_DEMO = os.environ.get("DESICART_ENABLE_LIVE", "") != "1"
REPO = "https://github.com/snehithareddy28/desi-cart"

EXAMPLES = {
    "Hindi": "bhaiya do packet Amul Taaza, aadha kilo pyaaz, 1 dozen ande aur Maggi ka bada wala",
    "Telugu": "rendu litres paalu, ara kilo kandi pappu, kottimeera, uppu",
    "Kannada": "Nandini haalu eradu packet mattu mosaru ondu kg",
    "Hindi, staples": "dedh kilo chini, chai patti 250 gram, 2 Dove sabun",
}
# Items where a plain keyword search puts a look-alike first.
TRICKY = ["aadha kilo pyaaz", "dedh kilo chini", "chai patti 250 gram", "2 litre doodh"]
PARSERS = {
    "Quick rules": "rules",
    "Rules + AI (most accurate)": "llm+hints",
    "AI only": "llm",
}


# Pictures are Microsoft's Fluent emoji (MIT licence), used as stand-ins: the practice catalogue has no product photos.
PIC_BASE = "https://cdn.jsdelivr.net/gh/microsoft/fluentui-emoji@main/assets"
PICS = [  # first match wins, so look-alike snacks come before the staples they borrow words from
    (("rings", "chips", "fries"), "French fries"), (("chocos", "cereal", "flakes", "coated"), "Bowl with spoon"),
    (("biscuit", "bikis", "cookie"), "Cookie"), (("tea",), "Teacup without handle"), (("coffee",), "Hot beverage"),
    (("onion",), "Onion"), (("potato", "aloo"), "Potato"), (("tomato",), "Tomato"), (("milk",), "Glass of milk"),
    (("curd", "yogurt", "dahi"), "Bowl with spoon"), (("egg",), "Egg"), (("sugar",), "Honey pot"), (("salt",), "Salt"),
    (("oil",), "Sunflower"), (("atta", "flour", "wheat"), "Sheaf of rice"), (("rice",), "Cooked rice"),
    (("dal", "lentil", "pappu"), "Beans"), (("noodle", "maggi"), "Steaming bowl"), (("bread",), "Bread"),
    (("butter", "ghee"), "Butter"), (("paneer", "cheese"), "Cheese wedge"), (("soap",), "Soap"),
    (("coriander", "mint", "curry lea"), "Herb"), (("chilli",), "Hot pepper"), (("garlic",), "Garlic"),
    (("ginger",), "Ginger root"), (("banana",), "Banana"), (("apple",), "Red apple"), (("lemon",), "Lemon"),
    (("carrot",), "Carrot"), (("coconut",), "Coconut"), (("peanut", "groundnut"), "Peanuts"),
]


def pic(name: str) -> str:
    """An <img> for a grocery item or product name."""
    low = name.lower()
    asset = next((a for keys, a in PICS if any(k in low for k in keys)), "Shopping bags")
    file = asset.lower().replace(" ", "_")
    return f"<img src='{PIC_BASE}/{asset.replace(' ', '%20')}/3D/{file}_3d.png' alt='' loading='lazy'>"


def esc(s) -> str:
    return html.escape(str(s))


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.header("About this demo" if PUBLIC_DEMO else "Settings")
    if PUBLIC_DEMO:
        st.info("Public demo. It uses a small invented catalogue and the rule-based parser. "
                "Nothing here touches Swiggy or any account.")
        live, has_llm, parser, rerank = False, False, "rules", False
        st.caption("Run it locally with DESICART_ENABLE_LIVE=1 for live Instamart search, "
                   "LLM parsing, speech and photo input. See the README.")
    else:
        source = st.radio("Where to shop", ["Practice catalogue (offline)", "My Swiggy Instamart"], index=0,
                          help="Practice uses a small invented catalogue. Instamart uses your Swiggy account.")
        live = source.startswith("My")
        from desicart.llm import llm_available

        has_llm = llm_available()
        if has_llm:
            parser = PARSERS[st.selectbox(
                "How to read your list", list(PARSERS), index=1,
                help="Rules are instant but miss typos and unusual words. AI takes a few seconds per list.")]
        else:
            parser = "rules"
            st.caption("Reading lists with quick rules. Add ANTHROPIC_API_KEY to .env, or set "
                       "DESICART_LLM_PROVIDER to claude-cli or local, to turn on AI reading, photos and double-checks.")
        rerank = st.toggle("Let AI double-check each pick", value=False, disabled=not has_llm,
                           help="Slower. The model looks at the top few products for every item.")

    address_id = None
    if live:
        from desicart.swiggy.oauth import SwiggyAuth

        if not SwiggyAuth.logged_in():
            st.warning("Not logged in to Swiggy.")
            if st.button("Log in (opens browser)"):
                with st.spinner("Finish phone + OTP in the browser tab..."):
                    SwiggyAuth().login()
                st.rerun()
            st.stop()
        if "addresses" not in st.session_state:
            from desicart.swiggy.client import LiveInstamart

            st.session_state.addresses = LiveInstamart().call("get_addresses", {}).get("addresses", [])
        opts = {f"{a.get('addressTag') or 'Address'}: {a.get('addressLine', '')[:40]}": a["id"]
                for a in st.session_state.addresses}
        if opts:
            address_id = opts[st.selectbox("Deliver to", list(opts))]
    show_details = st.toggle("Show how each pick was scored", value=False,
                             help="Adds the scoring table and timings for each item.")
    st.divider()
    if not PUBLIC_DEMO:
        st.caption("Desi Cart can only search, read and edit your cart. Checkout is blocked in code; "
                   "you review and pay in the Swiggy app.")
    st.caption(f"Built by [snehithareddy28](https://github.com/snehithareddy28) · [Source on GitHub]({REPO})")


def mock_client():
    """One practice cart per browser session, so visitors do not share a cart."""
    if "mock" not in st.session_state:
        from desicart.swiggy.mock import MockInstamart

        st.session_state.mock = MockInstamart()
    return st.session_state.mock


def build_agent() -> DesiCart:
    llm = None
    if has_llm and (parser != "rules" or rerank):
        from desicart.llm import LLM

        llm = LLM()
    if live:
        from desicart.swiggy.client import LiveInstamart

        client = LiveInstamart()
    else:
        client = mock_client()
    return DesiCart(client, parser=parser, llm=llm, address_id=address_id or ("addr_mock_home" if not live else None),
                    match_cfg=MatchConfig(use_rerank=rerank))


@st.cache_data(show_spinner=False)
def tricky_rows() -> list[dict]:
    """What plain keyword search puts first vs what Desi Cart picks, on the practice catalogue."""
    from desicart.swiggy.mock import MockInstamart

    client = MockInstamart()
    agent = DesiCart(client, parser="rules", address_id="addr_mock_home")
    rows = []
    for said in TRICKY:
        m = agent.plan(said).matches[0]
        top = candidates_from(client.call("search_products", {"query": m.item.query()}).get("products", []))[:1]
        if top and m.chosen:
            rows.append({"said": said, "plain": top[0].name, "plain_pack": top[0].quantity_desc,
                         "same": top[0].product_id == m.chosen.product_id,
                         "ours": m.chosen.name, "ours_pack": f"{m.chosen.quantity_desc} × {m.packs}"})
    return rows


def versus_table():
    cells = "<div class='head'>You say</div><div class='head'>Plain search puts first</div><div class='head'>Desi Cart picks</div>"
    for r in tricky_rows():
        cells += (
            f"<div class='say'>“{esc(r['said'])}”</div>"
            f"<div class='pick {'yes' if r['same'] else 'no'}'>{pic(r['plain'])}<div>{esc(r['plain'])}"
            f"<span>{esc(r['plain_pack'])}</span></div><div class='mark'>{'✓' if r['same'] else '✗'}</div></div>"
            f"<div class='pick yes'>{pic(r['ours'])}<div>{esc(r['ours'])}<span>{esc(r['ours_pack'])}</span></div>"
            f"<div class='mark'>✓</div></div>")
    st.markdown(f"<div class='vs'>{cells}</div>", unsafe_allow_html=True)
    st.markdown("<p class='muted' style='margin-top:10px'>Run just now on the practice catalogue. It is invented, but it "
                "copies two things real grocery search does: sponsored products get a boost, and snacks share words with "
                "staples. On a blind test of 120 mixed-language lists, quick rules read 48% of lists fully right and "
                f"Claude Haiku correcting them reads 91%. <a href='{REPO}#results-so-far'>See the benchmark</a>.</p>",
                unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def hero_items() -> tuple[str, list[dict]]:
    """A real run on the practice catalogue, shown in the header."""
    from desicart.swiggy.mock import MockInstamart

    said = "aadha kilo pyaaz, 2 litre doodh, 1 dozen ande"
    plan = DesiCart(MockInstamart(), parser="rules", address_id="addr_mock_home").plan(said)
    return said, [{"name": m.item.name.title(), "pack": f"{m.chosen.quantity_desc} × {m.packs}"}
                  for m in plan.matches if m.chosen]


def plain_top(match):
    """The product a plain search would put first for this item, when we can tell."""
    if live:
        return next((c for c in match.candidates if c.rank == 0), None)
    found = candidates_from(mock_client().call("search_products", {"query": match.item.query()}).get("products", []))
    return found[0] if found else None


def steps(current: int):
    names = ["Tell us your list", "Check the picks", "Send to your cart"]
    cells = "".join(
        f"<div class='{'on' if i == current else 'done' if i < current else ''}'><b>{'✓' if i < current else i}</b>{n}</div>"
        for i, n in enumerate(names, 1))
    st.markdown(f"<div class='steps'>{cells}</div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ header
said_demo, demo_items = hero_items()
minis = "".join(f"<div>{pic(i['name'])}{esc(i['name'])}<span>{esc(i['pack'])}</span></div>" for i in demo_items)
st.markdown(
    "<div class='hero'><div><span class='eyebrow'>Hindi · Telugu · Kannada · Tamil · English</span>"
    "<h1>Say it like you'd tell the <em>kirana bhaiya</em>.</h1>"
    "<p>Desi Cart reads a mixed-language grocery list and builds the cart: the right product, the right amount, "
    "and a question when it isn't sure.</p></div>"
    f"<div><div class='bubble'>“{esc(said_demo)}”</div><div class='arrow'>↓</div><div class='mini'>{minis}</div></div></div>",
    unsafe_allow_html=True)

if PUBLIC_DEMO:
    st.markdown("<div class='sect'>Why not just search?<small>Type “onion” into a grocery app and the first result "
                "can be a snack.</small></div>", unsafe_allow_html=True)
    versus_table()
else:
    with st.expander("Why not just search?"):
        versus_table()

plan = st.session_state.get("plan")
sent = st.session_state.get("sent")
steps(3 if sent else 2 if plan else 1)

# ------------------------------------------------------------------ step 1: the list
dc = build_agent()
run_text, run_items, meta, t_asr = None, None, {}, 0.0
if PUBLIC_DEMO:
    tab_text = st.container()
    tab_voice = tab_photo = None
else:
    tab_text, tab_voice, tab_photo = st.tabs(["Type", "Speak", "Photo of a list"])


def use_example():
    choice = st.session_state.get("example")
    if choice:
        st.session_state.text = EXAMPLES[choice]


with tab_text:
    if "text" not in st.session_state:
        st.session_state.text = EXAMPLES["Hindi"]
    st.pills("Try an example", list(EXAMPLES), key="example", on_change=use_example)
    text = st.text_area("Your list", key="text", height=90,
                        placeholder="e.g. aadha kilo pyaaz, 2 litre doodh, Maggi ka bada wala")
    if st.button("Build my cart", type="primary", disabled=not text.strip()):
        run_text = text

if tab_voice is not None:
    with tab_voice:
        audio = st.audio_input("Record your list")
        if audio is not None and st.button("Use this recording", type="primary"):
            t = time.perf_counter()
            try:
                with st.spinner("Listening to the recording..."):
                    run_text, ameta = dc.transcribe(audio.getvalue(), "list.wav")
                t_asr = time.perf_counter() - t
                meta["transcript"] = run_text
            except Exception as e:
                st.error(f"Could not turn the recording into text: {e}")

if tab_photo is not None:
    with tab_photo:
        if not has_llm:
            st.caption("Reading a photo needs AI reading turned on. See the sidebar.")
        img = st.file_uploader("Photo of a handwritten list", type=["jpg", "jpeg", "png", "webp"])
        if img is not None and st.button("Read this list", type="primary", disabled=not has_llm):
            t = time.perf_counter()
            try:
                with st.spinner("Reading the photo..."):
                    run_items, pmeta = dc.parse_image(img.getvalue(), img.type or "image/jpeg")
                meta.update(pmeta)
                meta["parse_s"] = time.perf_counter() - t
            except Exception as e:
                st.error(f"Could not read the photo: {e}")

new_plan = None
try:
    if run_text:
        with st.spinner("Reading your list and finding products..."):
            new_plan = dc.plan(run_text)
        new_plan.timings["asr_s"] = t_asr
        new_plan.meta.update(meta)
    elif run_items is not None:
        with st.spinner("Finding products..."):
            new_plan = dc.plan_items(run_items, meta.get("transcript", ""), meta)
        new_plan.timings["parse_s"] = meta.get("parse_s", 0)
except Exception as e:
    st.error(f"Could not build the cart: {e}")
if new_plan is not None:
    st.session_state.plan = new_plan
    st.session_state.plan_n = st.session_state.get("plan_n", 0) + 1
    st.session_state.pop("sent", None)
    st.rerun()

# ------------------------------------------------------------------ step 2: check the picks
def option_label(o) -> str:
    return f"{o.name} · {o.quantity_desc} · Rs {o.price:g}" + ("" if o.in_stock else " · out of stock")


def price_html(c, packs: int) -> str:
    line = f"<div class='price'>Rs {c.price * packs:,.0f}</div>"
    if c.mrp > c.price:
        off = round(100 * (c.mrp - c.price) / c.mrp)
        line += f"<div class='mrp'><s>Rs {c.mrp * packs:,.0f}</s> <span class='offp'>{off}% off</span></div>"
    return line


if plan and not sent:
    n = st.session_state.get("plan_n", 0)
    if not plan.matches:
        st.warning("I couldn't find any grocery items in that. Try writing items separated by commas.")
    if plan.meta.get("transcript"):
        st.info(f"Heard: “{plan.meta['transcript']}”")

    to_choose = sum(1 for m in plan.matches if m.needs_clarification and m.candidates)
    sub = (f"{len(plan.matches)} items found. {to_choose} need{'s' if to_choose == 1 else ''} your choice, "
           "because I wasn't sure enough to guess." if to_choose
           else f"{len(plan.matches)} items found. Change anything that looks wrong.")
    st.markdown(f"<div class='sect'>Check the picks<small>{sub}</small></div>", unsafe_allow_html=True)

    final = []
    for idx, m in enumerate(plan.matches):
        it = m.item
        words = it.query().split()
        name = " ".join(w for i, w in enumerate(words) if i == 0 or w.lower() != words[i - 1].lower())
        understood = name + (f", {it.qty}" if it.qty else "")
        said = f"<div class='said'>You said “{esc(it.raw)}” · understood as {esc(understood)}</div>"
        with st.container(border=True, key=f"item{n}_{idx}"):
            tile, info, qty, cost = st.columns([1, 6, 2, 2], vertical_alignment="top")
            tile.markdown(f"<div class='tile'>{pic(it.name)}</div>", unsafe_allow_html=True)
            if not m.candidates:
                info.markdown(f"<div class='pname'>{esc(name)}<span class='pill off'>Not found</span></div>"
                              f"<div class='pmeta'>Nothing suitable in the catalogue.</div>{said}", unsafe_allow_html=True)
                continue
            options = m.candidates[:4]
            labels = [option_label(o) for o in options] + ["Skip this item"]

            if m.needs_clarification:
                # Unsure: put the alternatives on the item itself, not behind a menu.
                info.markdown(f"<div class='pname'>{esc(name)}<span class='pill ask'>Please choose</span></div>{said}",
                              unsafe_allow_html=True)
                pick = info.radio("Which one did you mean?", labels, index=None, key=f"pick{n}_{idx}")
            else:
                default = options.index(m.chosen) if m.chosen in options else 0
                with cost.popover("Change", width="stretch"):
                    pick = st.radio("Pick a different product", labels, index=default, key=f"pick{n}_{idx}")
            chosen = options[labels.index(pick)] if pick and pick != "Skip this item" else None

            if chosen is None:
                if not m.needs_clarification:
                    info.markdown(f"<div class='pname'>{esc(name)}<span class='pill off'>Skipped</span></div>{said}",
                                  unsafe_allow_html=True)
            else:
                packs = qty.number_input("Packs", 1, 20, value=int(chosen.packs or m.packs),
                                         key=f"packs{n}_{idx}_{chosen.spin_id}")
                cost.markdown(price_html(chosen, packs), unsafe_allow_html=True)
                final.append((m, chosen, packs))
                if not m.needs_clarification:
                    changed = chosen is not m.chosen
                    cls, tag = (("ok", "Your choice") if changed else
                                ("ok", "Good match") if m.confidence >= 0.7 else ("mid", "Worth a look"))
                    tags = f"<span class='pill {cls}'>{tag}</span>"
                    if chosen.from_go_to:
                        tags += "<span class='pill off'>Bought before</span>"
                    if not chosen.in_stock:
                        tags += "<span class='pill ask'>Out of stock</span>"
                    note = ""
                    top = plain_top(m)
                    if top and top.product_id != chosen.product_id:
                        note = (f"<div class='plain'>Plain search puts first: {esc(top.name)} "
                                f"({esc(top.quantity_desc)})</div>")
                    info.markdown(f"<div class='pname'>{esc(chosen.name)}{tags}</div>"
                                  f"<div class='pmeta'>{esc(chosen.quantity_desc)} × {packs} · Rs {chosen.price:g} each</div>"
                                  f"{said}{note}<div style='height:6px'></div>", unsafe_allow_html=True)

            if show_details:
                with st.expander(f"How this was scored (confidence {m.confidence:.2f})"):
                    st.dataframe(pd.DataFrame([{
                        "product": c.name, "pack": c.quantity_desc, "Rs": c.price, "packs": c.packs,
                        **c.scores, "total": c.total, "in stock": c.in_stock, "ad": c.promoted}
                        for c in m.candidates]), width="stretch", hide_index=True)
                    st.caption(f"Ranking: {m.reason}")

    if show_details:
        tm = plan.timings
        st.caption("Timings: " + " · ".join(f"{k.replace('_s', '')} {v * 1000:.0f} ms" for k, v in tm.items() if v))

    # -------------------------------------------------------------- step 3: send
    est = sum(c.price * k for _, c, k in final)
    saved = sum(max(c.mrp - c.price, 0) * k for _, c, k in final)
    waiting = sum(1 for m in plan.matches if m.candidates) - len(final)
    # The total and the main button stay in view while you scroll the items.
    with st.container(key="cartbar"):
        left, go, again = st.columns([4, 3, 1.4], vertical_alignment="center")
        left.markdown(
            f"<div class='total'>Rs {est:,.0f} <span>{len(final)} item{'' if len(final) == 1 else 's'}"
            f"{f' · {waiting} still to choose or skipped' if waiting else ''}</span></div>"
            + (f"<div class='saved'>You save Rs {saved:,.0f} on MRP</div>" if saved else "")
            + "<div class='muted'>Delivery and other fees are added by the store.</div>", unsafe_allow_html=True)
        if go.button("Add to practice cart" if not live else "Add to my Instamart cart", type="primary",
                     disabled=not final, width="stretch"):
            for m, c, k in final:
                m.chosen, m.packs, m.needs_clarification = c, k, False
            try:
                with st.spinner("Adding to your cart..."):
                    st.session_state.sent = dc.apply([m for m, _, _ in final], merge=True)
                st.rerun()
            except Exception as e:
                st.error(f"Could not update the cart: {e}")
        if again.button("Start over", width="stretch"):
            st.session_state.pop("plan", None)
            st.rerun()
    if not live:
        st.caption("This is a practice cart on an invented catalogue. Nothing is ordered."
                   if PUBLIC_DEMO else "Practice cart only. Switch to My Swiggy Instamart in the sidebar to use your real cart.")
    else:
        st.caption("This adds to your real Instamart cart. Nothing is ordered until you review and pay in the Swiggy app.")

# ------------------------------------------------------------------ done
if sent:
    cart = sent
    st.success("Added to your Instamart cart. Open the Swiggy app to review and pay." if live
               else "Added to the practice cart. With a Swiggy login, this would be your real Instamart cart, "
                    "ready to review and pay in the Swiggy app.")
    with st.container(border=True):
        st.markdown("**In your cart now**")
        for i in cart.get("items", []):
            st.markdown(f"{esc(i.get('itemName', ''))} <span class='muted'>{esc(i.get('itemVariant', ''))} "
                        f"× {i.get('quantity', 1)}</span>", unsafe_allow_html=True)
        bill = cart.get("billBreakdown", {})
        if bill:
            st.divider()
            st.markdown("<span class='muted'>" + " · ".join(
                f"{esc(li['label'])}: Rs {esc(li['value'])}" for li in bill.get("lineItems", [])) + "</span>",
                unsafe_allow_html=True)
            to_pay = bill.get("toPay", {})
            st.markdown(f"**{to_pay.get('label', 'To pay')}: Rs {to_pay.get('value')}**")
    more, empty = st.columns([3, 1])
    if more.button("Add another list", type="primary", width="stretch"):
        st.session_state.pop("plan", None)
        st.session_state.pop("sent", None)
        st.rerun()
    with empty.popover("Empty cart", width="stretch"):
        st.write("This removes everything from " + ("your Instamart cart." if live else "the practice cart."))
        if st.button("Yes, empty it"):
            SafeInstamart(dc.client).call("clear_cart", {})
            st.session_state.pop("plan", None)
            st.session_state.pop("sent", None)
            st.toast("Cart emptied")
            st.rerun()
