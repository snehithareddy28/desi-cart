"""Desi Cart demo app.

    streamlit run app.py

Speak, type or photograph a code-mixed grocery list -> review the picks -> add to your
Instamart cart. Payment stays in the Swiggy app.
"""

from __future__ import annotations

import os
import time

import pandas as pd
import streamlit as st

from desicart.agent import DesiCart
from desicart.matcher import MatchConfig
from desicart.swiggy.client import SafeInstamart

st.set_page_config(page_title="Desi Cart", page_icon="🛒", layout="wide")
st.markdown("""
<style>
.block-container {padding-top: 1.6rem; max-width: 1100px;}
.pill {display:inline-block; padding:2px 10px; border-radius:999px; font-size:0.78rem; font-weight:600;}
.ok {background:#e7f6ec; color:#17643a;} .mid {background:#fff4dc; color:#8a5a00;} .ask {background:#fde8e8; color:#9b1c1c;}
.line {border:1px solid rgba(128,128,128,.25); border-radius:12px; padding:12px 16px; margin-bottom:10px;}
.said {color:#6b7280; font-size:0.85rem;}
</style>""", unsafe_allow_html=True)

# Live Swiggy mode, speech and photo input are off unless DESICART_ENABLE_LIVE=1 is set.
# The hosted demo never sets it, so it cannot reach Swiggy or spend API credits.
PUBLIC_DEMO = os.environ.get("DESICART_ENABLE_LIVE", "") != "1"

EXAMPLES = [
    "bhaiya do packet Amul Taaza, aadha kilo pyaaz, 1 dozen ande aur Maggi ka bada wala",
    "rendu litres paalu, ara kilo kandi pappu, kottimeera, uppu",
    "Nandini haalu eradu packet mattu mosaru ondu kg",
    "dedh kilo chini, chai patti 250 gram, 2 Dove sabun",
]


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
        source = st.radio("Catalogue", ["Demo (offline)", "Live Swiggy Instamart"], index=0,
                          help="Demo uses a small invented catalogue. Live uses your Swiggy account.")
        live = source.startswith("Live")
        has_llm = bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("OPENAI_API_KEY"))
        parser = st.selectbox("Parser", ["rules", "llm+hints", "llm"], index=1 if has_llm else 0,
                              help="rules: fast lexicon parser. llm: model parses. llm+hints: model fixes the rule draft.")
        rerank = st.toggle("LLM re-rank of top picks", value=False, disabled=not has_llm)
        if not has_llm:
            st.caption("Add ANTHROPIC_API_KEY to .env to enable LLM parsing, photos and re-rank.")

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
    st.divider()
    if not PUBLIC_DEMO:
        st.caption("Desi Cart can only search, read and edit your cart. Checkout is blocked in code; "
                   "you review and pay in the Swiggy app.")
    st.caption("Built by [snehithareddy28](https://github.com/snehithareddy28) · "
               "[Source on GitHub](https://github.com/snehithareddy28/desi-cart)")


@st.cache_resource
def mock_client():
    from desicart.swiggy.mock import MockInstamart

    return MockInstamart()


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


# ------------------------------------------------------------------ input
st.title("🛒 Desi Cart")
st.caption("Say it the way you'd tell your kirana bhaiya. Hindi, Telugu, Kannada, Tamil, English, all mixed up.")

dc = build_agent()
run_text, run_items, meta, t_asr = None, None, {}, 0.0
if PUBLIC_DEMO:
    tab_text = st.container()
    tab_voice = tab_photo = None
else:
    tab_voice, tab_text, tab_photo = st.tabs(["🎙️ Speak", "⌨️ Type", "📷 Photo of list"])

if tab_voice is not None:
  with tab_voice:
    audio = st.audio_input("Record your list")
    if audio is not None and st.button("Use this recording", type="primary"):
        t = time.perf_counter()
        try:
            run_text, ameta = dc.transcribe(audio.getvalue(), "list.wav")
            t_asr = time.perf_counter() - t
            meta["transcript"] = run_text
        except Exception as e:
            st.error(f"Speech-to-text failed: {e}")

with tab_text:
    if "text" not in st.session_state:
        st.session_state.text = EXAMPLES[0]
    cols = st.columns(len(EXAMPLES))
    for c, ex in zip(cols, EXAMPLES):
        if c.button(ex[:28] + "…", width="stretch"):
            st.session_state.text = ex
    text = st.text_area("Shopping list", key="text", height=90)
    if st.button("Build cart", type="primary"):
        run_text = text

if tab_photo is not None:
  with tab_photo:
    img = st.file_uploader("Photo of a handwritten list", type=["jpg", "jpeg", "png", "webp"])
    if img is not None and st.button("Read this list", type="primary", disabled=not has_llm):
        t = time.perf_counter()
        run_items, pmeta = dc.parse_image(img.getvalue(), img.type or "image/jpeg")
        meta.update(pmeta)
        meta["parse_s"] = time.perf_counter() - t

if run_text:
    plan = dc.plan(run_text)
    plan.timings["asr_s"] = t_asr
    plan.meta.update(meta)
    st.session_state.plan = plan
elif run_items is not None:
    plan = dc.plan_items(run_items, meta.get("transcript", ""), meta)
    plan.timings["parse_s"] = meta.get("parse_s", 0)
    st.session_state.plan = plan

# ------------------------------------------------------------------ review
plan = st.session_state.get("plan")
if plan:
    if plan.meta.get("transcript"):
        st.info(f"Heard / read: “{plan.meta['transcript']}”")
    tm = plan.timings
    st.caption(" · ".join(f"{k.replace('_s', '')} {v * 1000:.0f} ms" for k, v in tm.items() if v))

    with st.expander("Parsed items", expanded=False):
        st.dataframe(pd.DataFrame([{
            "said": i.raw, "item": i.name, "brand": i.brand or "", "qty": str(i.qty or ""),
            "size": i.size_hint or "", "variant": i.variant or ""} for i in plan.items]),
            width="stretch", hide_index=True)

    st.subheader("Your cart" if PUBLIC_DEMO else "Your cart, before it goes to Swiggy")
    final = []
    for idx, m in enumerate(plan.matches):
        it = m.item
        with st.container(border=True):
            left, right = st.columns([3, 2])
            cls = "ask" if m.needs_clarification else ("ok" if m.confidence >= 0.7 else "mid")
            tag = "please pick" if m.needs_clarification else f"confidence {m.confidence:.2f}"
            left.markdown(f"**{it.query()}** {('· ' + str(it.qty)) if it.qty else ''} "
                          f"<span class='pill {cls}'>{tag}</span><br><span class='said'>“{it.raw}”</span>",
                          unsafe_allow_html=True)
            if not m.candidates:
                right.write("Nothing suitable on Instamart here.")
                continue
            options = m.candidates[:4]
            labels = [o.label() for o in options] + ["Skip this item"]
            default = 0 if m.chosen in options else len(labels) - 1
            if m.needs_clarification:
                default = len(labels) - 1
            pick = right.selectbox("Product", labels, index=default, key=f"pick{idx}", label_visibility="collapsed")
            packs = right.number_input("Packs", 1, 20, value=int(m.packs), key=f"packs{idx}")
            if pick != "Skip this item":
                chosen = options[labels.index(pick)]
                final.append((m, chosen, packs))
            with st.expander("Why this pick?"):
                st.dataframe(pd.DataFrame([{
                    "product": c.name, "pack": c.quantity_desc, "Rs": c.price, "packs": c.packs,
                    **c.scores, "total": c.total, "in stock": c.in_stock, "ad": c.promoted}
                    for c in m.candidates]), width="stretch", hide_index=True)
                st.caption(f"Ranking: {m.reason}")

    est = sum(c.price * n for _, c, n in final)
    st.markdown(f"**Estimated total: Rs {est:,.0f}** for {len(final)} lines")
    if st.button("Add to demo cart" if PUBLIC_DEMO else "Add to my Instamart cart", type="primary", disabled=not final):
        for m, c, n in final:
            m.chosen, m.packs, m.needs_clarification = c, n, False
        cart = dc.apply([m for m, _, _ in final], merge=True)
        st.success("Added to the demo cart. In live mode this is your Instamart cart, and you pay in the Swiggy app."
                   if PUBLIC_DEMO else "Added. Open the Swiggy app to review and pay.")
        st.dataframe(pd.DataFrame([{"item": i["itemName"], "pack": i.get("itemVariant", ""), "qty": i["quantity"]}
                                   for i in cart.get("items", [])]), hide_index=True, width="stretch")
        bill = cart.get("billBreakdown", {})
        if bill:
            st.write(" · ".join(f"{li['label']}: Rs {li['value']}" for li in bill.get("lineItems", [])))
            st.markdown(f"**{bill.get('toPay', {}).get('label', 'To pay')}: Rs {bill.get('toPay', {}).get('value')}**")
    if st.button("Clear cart"):
        SafeInstamart(dc.client).call("clear_cart", {})
        st.toast("Cart cleared")
