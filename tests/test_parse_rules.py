import pytest

from desicart.models import Qty
from desicart.parse_rules import parse


def names(text):
    return [i.name for i in parse(text)]


@pytest.mark.parametrize("text,expected", [
    ("do packet Amul Taaza, aadha kilo pyaaz, Maggi ka bada wala", ["toned milk", "onion", "noodles"]),
    ("pyaaz do kilo aloo teen kilo", ["onion", "potato"]),
    ("rendu packets paalu, ara kilo ullipayalu", ["milk", "onion"]),
    ("eradu kg eerulli mattu ondu litre haalu", ["onion", "milk"]),
    ("oru kilo vengayam, rendu litre paal", ["onion", "milk"]),
    ("bhaiya do packet Amul Taaza", ["toned milk"]),
])
def test_items(text, expected):
    assert names(text) == expected


def test_quantities():
    a, b, c = parse("do packet Amul Taaza, aadha kilo pyaaz, Maggi ka bada wala")
    assert a.qty == Qty(2, "pack") and a.brand == "Amul"
    assert b.qty == Qty(0.5, "kg")
    assert c.qty is None and c.size_hint == "large" and c.brand == "Maggi"


def test_fractions():
    assert parse("paune do kilo tamatar")[0].qty == Qty(1.75, "kg")
    assert parse("dedh kilo chini")[0].qty == Qty(1.5, "kg")
    assert parse("pav kilo adrak")[0].qty == Qty(0.25, "kg")


def test_pav_is_bread_without_unit():
    assert names("ladi pav") == ["pav bread"]


def test_digits_glued_to_units():
    eggs, paneer = parse("1 dozen ande aur 500g paneer")
    assert eggs.qty == Qty(1, "dozen") and paneer.qty == Qty(500, "g")
