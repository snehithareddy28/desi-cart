from desicart.models import Qty
from desicart.units import approx_mass, packs_needed, parse_pack


def test_parse_pack():
    assert parse_pack("500 g") == Qty(500, "g")
    assert parse_pack("1 kg") == Qty(1000, "g")
    assert parse_pack("1 L") == Qty(1000, "ml")
    assert parse_pack("3 x 125 g") == Qty(375, "g")
    assert parse_pack("280 g (Pack of 4)") == Qty(280, "g")
    assert parse_pack("Pack of 6") == Qty(6, "pc")
    assert parse_pack("6 pcs") == Qty(6, "pc")
    assert parse_pack("25 bags") is None


def test_approx_mass():
    assert approx_mass("1 pc (approx. 400-600 g)") == 500


def test_packs_mass():
    assert packs_needed(Qty(0.5, "kg"), Qty(500, "g")) == (1, 1.0)
    assert packs_needed(Qty(2, "kg"), Qty(1000, "g")) == (2, 1.0)
    n, fit = packs_needed(Qty(0.5, "kg"), Qty(1000, "g"))
    assert n == 1 and fit == 0.0


def test_packs_counts():
    assert packs_needed(Qty(2, "pack"), Qty(500, "ml"))[0] == 2
    assert packs_needed(Qty(1, "dozen"), Qty(6, "pc"))[0] == 2
    assert packs_needed(Qty(4, "pc"), Qty(3, "pc"))[0] == 2      # never under-buy noticeably
    assert packs_needed(Qty(2, "pc"), Qty(125, "g"))[0] == 2     # "2 Dove soap"
    assert packs_needed(None, Qty(500, "g")) == (1, 0.6)
