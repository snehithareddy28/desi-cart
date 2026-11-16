import pytest

from desicart.agent import DesiCart
from desicart.matcher import MatchConfig
from desicart.swiggy.client import CheckoutBlocked, SafeInstamart, unwrap
from desicart.swiggy.mock import MockInstamart
from desicart.swiggy.transport import parse_sse


def plan(text, **kw):
    return DesiCart(MockInstamart(), **kw).plan(text)


def test_avoids_lookalikes():
    p = plan("aadha kilo pyaaz, ek kilo aloo, dedh kilo chini, chai patti, ek kilo tamatar")
    chosen = [m.chosen.name for m in p.matches]
    assert chosen[0] == "Onion (Pyaz)"                    # not "Onion Rings" (promoted)
    assert chosen[1] == "Potato (Aloo)"                   # not potato chips
    assert chosen[2] == "Sugar (Cheeni)"                  # not sugar-coated cereal
    assert "Tea Bags" not in chosen[3]                    # not ginger tea bags
    assert "Ketchup" not in chosen[4]


def test_pack_math_and_size_hint():
    p = plan("2 litre doodh, Maggi ka bada wala, 1 dozen ande")
    milk, maggi, eggs = p.matches
    assert milk.packs * milk.chosen.pack.value == 2000
    assert "Pack of 8" in maggi.chosen.quantity_desc
    assert eggs.packs * eggs.chosen.pack.value == 12


def test_brand_respected():
    p = plan("Nandini haalu eradu packet")
    assert p.matches[0].chosen.brand == "Nandini" and p.matches[0].packs == 2


def test_go_to_prior_used_with_address():
    p = plan("ek litre doodh", address_id="addr_mock_home")
    assert p.matches[0].chosen.brand == "Nandini"         # in the mock go-to list
    assert p.matches[0].chosen.scores["goto"] == 1.0


def test_unknown_item_asks():
    m = plan("quinoa 500 g").matches[0]
    assert m.needs_clarification


def test_apply_merges_existing_cart():
    dc = DesiCart(MockInstamart())
    dc.apply(dc.plan("ek kilo aloo").matches)
    cart = dc.apply(dc.plan("aadha kilo pyaaz").matches)
    names = {i["itemName"] for i in cart["items"]}
    assert names == {"Potato (Aloo)", "Onion (Pyaz)"}


def test_checkout_is_blocked():
    safe = SafeInstamart(MockInstamart())
    for tool in ("checkout", "confirm_order", "get_payment_options", "place_food_order"):
        with pytest.raises(CheckoutBlocked):
            safe.call(tool, {})


def test_agent_always_wraps_client_in_guard():
    dc = DesiCart(MockInstamart())
    with pytest.raises(CheckoutBlocked):
        dc.client.call("checkout", {})


def test_unwrap_variants():
    data = {"products": []}
    assert unwrap({"structuredContent": {"success": True, "data": data}}) == data
    assert unwrap({"content": [{"type": "text", "text": '{"success": true, "data": {"products": []}}'}]}) == data
    assert unwrap({"structuredContent": {"result": '{"success": true, "data": {"products": []}}'}}) == data
    with pytest.raises(Exception):
        unwrap({"structuredContent": {"success": False, "error": {"message": "ADDRESS_NOT_SERVICEABLE"}}})


def test_parse_sse_picks_matching_id():
    body = 'event: message\ndata: {"jsonrpc":"2.0","method":"notifications/progress"}\n\n' \
           'event: message\ndata: {"jsonrpc":"2.0","id":7,"result":{"ok":true}}\n\n'
    assert parse_sse(body, 7)["result"] == {"ok": True}


def test_baseline_never_asks():
    cfg = MatchConfig(label="naive", use_goto=False, use_size=False, use_typeword_penalty=False,
                      w_name=0.0, w_brand=0.0, allow_ask=False, tiebreak="search")
    m = DesiCart(MockInstamart(), match_cfg=cfg).plan("aadha kilo pyaaz").matches[0]
    assert not m.needs_clarification
    assert m.chosen.name == "Bingo Mad Angles Onion Rings"   # what naive top-1 search picks


def test_embed_score_uses_fixed_scale(monkeypatch):
    # Fake model: 0.85 for the right title, 0.80 for the rest -> 0.5 and 0.0 on the fixed scale.
    import desicart.embed as embed

    monkeypatch.setattr(embed, "similarities", lambda q, titles: [0.85 if "Pyaz" in t else 0.80 for t in titles])
    cfg = MatchConfig(use_embed=True)
    m = DesiCart(MockInstamart(), match_cfg=cfg).plan("aadha kilo pyaaz").matches[0]
    embeds = [c.scores["embed"] for c in m.candidates]
    assert min(embeds) == 0.0 and max(embeds) == 0.5
    assert m.chosen.name == "Onion (Pyaz)" and m.chosen.scores["embed"] == 0.5


def test_top_products_counts_distinct_products():
    from bench.eval_match import top_products

    m = DesiCart(MockInstamart()).plan("2 litre doodh").matches[0]
    top = top_products(m, 3)
    assert m.chosen.product_id in top and len(top) <= 3
