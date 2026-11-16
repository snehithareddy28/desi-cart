"""desicart command line.

    desicart login                      # Swiggy phone + OTP in your browser
    desicart tools                      # list live Instamart tools (sanity check)
    desicart addresses
    desicart plan "do packet amul taaza, aadha kilo pyaaz"          # dry run, no cart change
    desicart plan "..." --mock                                     # offline catalogue
    desicart cart "..." --address-id <id>                          # plan, confirm, add to cart
    desicart show-cart | clear-cart
"""

from __future__ import annotations

import argparse
import json
import sys

from .agent import DesiCart, Plan
from .matcher import MatchConfig


def _client(mock: bool):
    if mock:
        from .swiggy.mock import MockInstamart

        return MockInstamart()
    from .swiggy.client import LiveInstamart

    return LiveInstamart()


def _llm(needed: bool):
    if not needed:
        return None
    from .llm import LLM

    return LLM()


def print_plan(p: Plan) -> None:
    print(f"\nInput: {p.text}")
    for i, m in enumerate(p.matches, 1):
        it = m.item
        want = f"{it.qty}" if it.qty else "-"
        head = f"{i}. {it.query()} [{want}{', ' + it.size_hint if it.size_hint else ''}]"
        if not m.chosen:
            print(f"{head}\n     ? nothing suitable found ({m.reason})")
            continue
        c = m.chosen
        flag = "  <- please confirm" if m.needs_clarification else ""
        print(f"{head}\n     -> {c.name} | {c.quantity_desc} x {m.packs} = Rs {c.price * m.packs:g}"
              f"  (confidence {m.confidence:.2f}){flag}")
        if m.needs_clarification:
            for j, alt in enumerate(m.candidates[:3], 1):
                print(f"        option {j}: {alt.label()}")
    print(f"\nEstimated total: Rs {p.total():g}   "
          f"(parse {p.timings.get('parse_s', 0) * 1000:.0f} ms, match {p.timings.get('match_s', 0) * 1000:.0f} ms)")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="desicart", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("login")
    sub.add_parser("logout")
    sub.add_parser("tools")
    sub.add_parser("addresses")
    for name in ("plan", "cart"):
        sp = sub.add_parser(name)
        sp.add_argument("text")
        sp.add_argument("--mock", action="store_true")
        sp.add_argument("--parser", default="rules", choices=["rules", "llm", "llm+hints"])
        sp.add_argument("--rerank", action="store_true", help="LLM re-ranks the top candidates")
        sp.add_argument("--address-id", default=None)
        sp.add_argument("--json", action="store_true")
        if name == "cart":
            sp.add_argument("--yes", action="store_true", help="skip the confirmation prompt")
            sp.add_argument("--replace", action="store_true", help="replace the cart instead of adding")
    for name in ("show-cart", "clear-cart"):
        sp = sub.add_parser(name)
        sp.add_argument("--mock", action="store_true")
    a = ap.parse_args(argv)

    if a.cmd == "login":
        from .swiggy.oauth import SwiggyAuth

        tok = SwiggyAuth().login()
        print(f"Logged in. Token valid for ~{int(float(tok.get('expires_in', 0)) / 86400)} days.")
        return 0
    if a.cmd == "logout":
        from .swiggy.oauth import SwiggyAuth

        SwiggyAuth.logout()
        print("Logged out locally.")
        return 0
    if a.cmd == "tools":
        from .swiggy.client import LiveInstamart

        for t in LiveInstamart().list_tools():
            print(f"- {t['name']}: {(t.get('description') or '')[:90]}")
        return 0
    if a.cmd == "addresses":
        from .swiggy.client import LiveInstamart

        data = LiveInstamart().call("get_addresses", {})
        for ad in data.get("addresses", []):
            print(f"{ad['id']}  {ad.get('addressTag') or ''}  {ad.get('addressLine', '')[:70]}")
        print(f"\nsuggested: {data.get('resolution', {}).get('defaultAddressId')}  (pass with --address-id)")
        return 0
    if a.cmd in ("show-cart", "clear-cart"):
        from .swiggy.client import SafeInstamart

        c = SafeInstamart(_client(a.mock))
        if a.cmd == "clear-cart":
            c.call("clear_cart", {})
            print("Cart cleared.")
            return 0
        cart = c.call("get_cart", {})
        for it in cart.get("items", []):
            print(f"- {it['itemName']} ({it.get('itemVariant', '')}) x {it['quantity']}")
        print(f"To pay: Rs {cart.get('billBreakdown', {}).get('toPay', {}).get('value', cart.get('cartTotalAmount'))}")
        return 0

    llm = _llm(a.parser != "rules" or a.rerank)
    dc = DesiCart(_client(a.mock), parser=a.parser, llm=llm, address_id=a.address_id,
                  match_cfg=MatchConfig(use_rerank=a.rerank))
    plan = dc.plan(a.text)
    if a.json:
        print(json.dumps({"items": [i.to_dict() for i in plan.items],
                          "lines": [{"item": m.item.query(), "product": m.chosen.name if m.chosen else None,
                                     "pack": m.chosen.quantity_desc if m.chosen else None, "packs": m.packs,
                                     "confidence": m.confidence, "ask": m.needs_clarification}
                                    for m in plan.matches]}, indent=1, ensure_ascii=False))
    else:
        print_plan(plan)
    if a.cmd == "plan":
        return 0
    if plan.needs_input():
        print("\nSome lines need your choice; they will be skipped. Use the web app to pick them.")
    if not a.yes and input("\nAdd these to your Instamart cart? [y/N] ").strip().lower() != "y":
        print("Nothing changed.")
        return 0
    cart = dc.apply(plan.matches, merge=not a.replace)
    print(f"\nCart updated: {len(cart.get('items', []))} lines, "
          f"to pay Rs {cart.get('billBreakdown', {}).get('toPay', {}).get('value', cart.get('cartTotalAmount'))}.")
    print("Review and pay in the Swiggy app. Desi Cart never checks out.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
