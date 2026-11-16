"""Offline stand-in for the Instamart MCP server.

A small invented catalogue (prices are made up) that mimics the shapes the real
tools return, including the annoying parts: promoted distractors at the top
("Onion Rings" for "onion"), several pack sizes per product, out-of-stock
variants, and English names with Hindi in brackets.

Used for unit tests, CI, and demoing the UI without logging in.
It is NOT used for any accuracy claims about the live system.
"""

from __future__ import annotations

import copy
import hashlib
import re
from typing import Any

# (canon, brand, display name, tags, [(quantityDescription, mrp, offerPrice, in_stock)], promoted)
V = tuple
SPEC: list[tuple] = [
    # ---- vegetables
    ("onion", "Daily Farm", "Onion (Pyaz)", "pyaz pyaaz kanda vegetable", [("500 g", 30, 24, 1), ("1 kg", 55, 45, 1), ("2 kg", 105, 86, 1)], 0),
    ("onion", "Daily Farm", "Onion - Small (Sambar Onion)", "chinna vengayam shallot", [("250 g", 40, 35, 1)], 0),
    (None, "Bingo", "Bingo Mad Angles Onion Rings", "chips snack onion", [("72 g", 20, 20, 1)], 1),
    ("potato", "Daily Farm", "Potato (Aloo)", "aloo batata vegetable", [("500 g", 25, 20, 1), ("1 kg", 45, 38, 1), ("2 kg", 88, 72, 1)], 0),
    ("potato chips", "Lay's", "Lay's Classic Salted Potato Chips", "chips snack potato", [("52 g", 20, 20, 1), ("90 g", 40, 38, 1)], 1),
    ("tomato", "Daily Farm", "Tomato - Hybrid (Tamatar)", "tamatar vegetable", [("500 g", 28, 22, 1), ("1 kg", 52, 42, 1)], 0),
    ("tomato", "Daily Farm", "Tomato - Country (Nati)", "nati desi tomato", [("500 g", 32, 26, 1)], 0),
    ("tomato ketchup", "Kissan", "Kissan Fresh Tomato Ketchup", "sauce ketchup tomato", [("500 g", 135, 120, 1), ("950 g", 200, 179, 1)], 1),
    ("ginger", "Daily Farm", "Ginger (Adrak)", "adrak allam", [("100 g", 18, 15, 1), ("250 g", 40, 34, 1)], 0),
    (None, "Real", "Ginger Lemon Honey Tea Bags", "tea ginger", [("25 bags", 150, 135, 1)], 1),
    ("garlic", "Daily Farm", "Garlic (Lehsun)", "lehsun lahsun vellulli", [("100 g", 30, 26, 1), ("250 g", 70, 60, 1)], 0),
    ("green chilli", "Daily Farm", "Green Chilli (Hari Mirch)", "hari mirch mirchi mirapakaya", [("100 g", 12, 10, 1), ("250 g", 28, 24, 1)], 0),
    ("coriander leaves", "Daily Farm", "Coriander Leaves (Dhaniya)", "dhaniya kothmir kottimeera bunch", [("100 g", 15, 12, 1), ("1 bunch", 20, 18, 1)], 0),
    ("coriander powder", "Everest", "Everest Coriander Powder (Dhaniya Powder)", "masala dhaniya powder", [("100 g", 42, 40, 1)], 0),
    ("mint leaves", "Daily Farm", "Mint Leaves (Pudina)", "pudina bunch", [("100 g", 18, 15, 1)], 0),
    ("curry leaves", "Daily Farm", "Curry Leaves (Kadi Patta)", "kadi patta karivepaku", [("50 g", 10, 8, 1)], 0),
    ("lemon", "Daily Farm", "Lemon (Nimbu)", "nimbu nimmakaya", [("3 pcs", 20, 15, 1), ("250 g", 40, 32, 1)], 0),
    ("cucumber", "Daily Farm", "Cucumber (Kheera)", "kheera kakdi", [("500 g", 30, 25, 1)], 0),
    ("carrot", "Daily Farm", "Carrot - Orange (Gajar)", "gajar", [("500 g", 35, 29, 1), ("1 kg", 65, 55, 1)], 0),
    ("lady finger", "Daily Farm", "Lady Finger (Bhindi)", "bhindi okra bendakaya", [("250 g", 22, 19, 1), ("500 g", 42, 36, 1)], 0),
    ("brinjal", "Daily Farm", "Brinjal - Purple (Baingan)", "baingan vankaya", [("500 g", 35, 28, 1)], 0),
    ("cauliflower", "Daily Farm", "Cauliflower (Gobhi)", "gobhi gobi", [("1 pc (approx. 400-600 g)", 40, 34, 1)], 0),
    ("cabbage", "Daily Farm", "Cabbage (Patta Gobhi)", "patta gobhi", [("1 pc (approx. 500-800 g)", 35, 28, 1)], 0),
    ("spinach", "Daily Farm", "Spinach (Palak)", "palak", [("250 g", 25, 20, 1)], 0),
    ("methi leaves", "Daily Farm", "Methi Leaves (Fenugreek)", "methi", [("100 g", 15, 12, 1)], 0),
    ("bottle gourd", "Daily Farm", "Bottle Gourd (Lauki)", "lauki doodhi", [("1 pc (approx. 500-700 g)", 35, 30, 1)], 0),
    ("capsicum", "Daily Farm", "Capsicum - Green (Shimla Mirch)", "shimla mirch", [("250 g", 30, 25, 1)], 0),
    ("green peas", "Daily Farm", "Green Peas (Matar)", "matar", [("250 g", 40, 32, 1), ("500 g", 75, 62, 1)], 0),
    ("green peas", "Safal", "Safal Frozen Green Peas", "frozen matar", [("500 g", 120, 105, 1)], 0),
    ("beans", "Daily Farm", "Beans - French", "beans", [("250 g", 30, 26, 1)], 0),
    ("sweet corn", "Daily Farm", "Sweet Corn (Bhutta)", "bhutta makka", [("2 pcs", 50, 40, 1)], 0),
    ("mushroom", "Daily Farm", "Button Mushroom", "mushroom", [("200 g", 60, 50, 1)], 0),
    # ---- fruits
    ("banana", "Daily Farm", "Banana - Robusta (Kela)", "kela arati baale", [("6 pcs", 45, 38, 1), ("12 pcs", 85, 72, 1)], 0),
    ("banana", "Daily Farm", "Banana - Yelakki", "yelakki elaichi kela", [("500 g", 60, 52, 1)], 0),
    ("apple", "Daily Farm", "Apple - Shimla (Seb)", "seb", [("4 pcs", 160, 140, 1), ("1 kg", 220, 199, 1)], 0),
    ("mango", "Daily Farm", "Mango - Alphonso (Aam)", "aam", [("1 kg", 300, 260, 0)], 0),
    ("grapes", "Daily Farm", "Grapes - Green Seedless (Angoor)", "angoor", [("500 g", 90, 78, 1)], 0),
    ("orange", "Daily Farm", "Orange - Nagpur (Santra)", "santra", [("1 kg", 120, 99, 1)], 0),
    ("papaya", "Daily Farm", "Papaya (Papita)", "papita", [("1 pc (approx. 800-1200 g)", 60, 52, 1)], 0),
    ("pomegranate", "Daily Farm", "Pomegranate (Anaar)", "anaar", [("500 g", 120, 105, 1)], 0),
    ("watermelon", "Daily Farm", "Watermelon (Tarbooz)", "tarbooz", [("1 pc (approx. 2000-3000 g)", 90, 79, 1)], 0),
    ("coconut", "Daily Farm", "Coconut (Nariyal)", "nariyal", [("1 pc", 45, 38, 1)], 0),
    # ---- dairy & eggs
    ("toned milk", "Amul", "Amul Taaza Toned Milk", "doodh milk taaza", [("500 ml", 28, 28, 1), ("1 L", 56, 56, 1)], 0),
    ("full cream milk", "Amul", "Amul Gold Full Cream Milk", "doodh milk gold", [("500 ml", 35, 35, 1), ("1 L", 70, 70, 1)], 0),
    ("toned milk", "Nandini", "Nandini Toned Milk (Blue)", "haalu milk", [("500 ml", 24, 24, 1), ("1 L", 47, 47, 1)], 0),
    ("full cream milk", "Nandini", "Nandini Shubham Full Cream Milk", "haalu milk", [("500 ml", 30, 30, 1)], 0),
    ("toned milk", "Heritage", "Heritage Toned Milk", "paalu milk", [("500 ml", 27, 27, 1), ("1 L", 54, 54, 1)], 0),
    ("full cream milk", "Akshayakalpa", "Akshayakalpa Organic Whole Milk", "milk organic", [("1 L", 105, 105, 1)], 0),
    (None, "Britannia", "Britannia Milk Bikis Biscuits", "biscuits milk", [("200 g", 30, 28, 1)], 1),
    ("curd", "Nandini", "Nandini Curd (Mosaru)", "dahi curd mosaru", [("500 g", 30, 30, 1), ("1 kg", 55, 55, 1)], 0),
    ("curd", "Amul", "Amul Masti Dahi", "dahi curd", [("400 g", 35, 35, 1), ("1 kg", 77, 77, 1)], 0),
    ("curd", "Milky Mist", "Milky Mist Set Curd", "dahi thayir", [("400 g", 45, 42, 1)], 0),
    ("greek yogurt", "Epigamia", "Epigamia Greek Yogurt - Natural", "yogurt", [("90 g", 50, 45, 1)], 0),
    ("paneer", "Amul", "Amul Fresh Paneer", "paneer cottage cheese", [("200 g", 90, 88, 1), ("1 kg", 420, 399, 1)], 0),
    ("paneer", "Milky Mist", "Milky Mist Paneer", "paneer", [("200 g", 95, 90, 1), ("500 g", 230, 215, 1)], 0),
    ("butter", "Amul", "Amul Butter - Pasteurised", "makhan butter", [("100 g", 60, 58, 1), ("500 g", 285, 280, 1)], 0),
    ("butter", "Nandini", "Nandini Butter", "butter", [("100 g", 55, 55, 1)], 0),
    ("ghee", "Amul", "Amul Pure Ghee", "ghee", [("500 ml", 340, 325, 1), ("1 L", 650, 630, 1)], 0),
    ("ghee", "Nandini", "Nandini Ghee", "ghee tuppa", [("500 ml", 320, 310, 1), ("1 L", 615, 600, 1)], 0),
    ("fresh cream", "Amul", "Amul Fresh Cream", "malai cream", [("250 ml", 70, 68, 1)], 0),
    ("buttermilk", "Nandini", "Nandini Majjige Buttermilk", "chaas buttermilk majjige", [("200 ml", 10, 10, 1), ("500 ml", 22, 22, 1)], 0),
    ("cheese", "Amul", "Amul Cheese Slices", "cheese", [("200 g", 150, 145, 1)], 0),
    ("eggs", "Eggoz", "Eggoz Farm Fresh White Eggs", "anda eggs", [("6 pcs", 60, 54, 1), ("12 pcs", 115, 105, 1), ("30 pcs", 270, 249, 1)], 0),
    ("eggs", "Daily Farm", "Farm Eggs - Regular", "anda egg muttai motte", [("6 pcs", 48, 44, 1), ("30 pcs", 230, 210, 1)], 0),
    (None, "Kellogg's", "Kellogg's Corn Flakes Original", "breakfast cereal", [("475 g", 220, 199, 1)], 1),
    # ---- staples
    ("rice", "Daily Farm", "Sona Masoori Raw Rice (Chawal)", "chawal rice sona masoori akki biyyam arisi", [("1 kg", 85, 72, 1), ("5 kg", 399, 345, 1)], 0),
    ("basmati rice", "India Gate", "India Gate Basmati Rice - Classic", "basmati chawal", [("1 kg", 210, 185, 1), ("5 kg", 950, 860, 1)], 0),
    ("basmati rice", "Daawat", "Daawat Rozana Basmati Rice", "basmati", [("1 kg", 140, 119, 1)], 0),
    ("atta", "Aashirvaad", "Aashirvaad Shudh Chakki Atta", "atta wheat flour gehun", [("1 kg", 68, 62, 1), ("5 kg", 300, 265, 1), ("10 kg", 560, 499, 1)], 0),
    ("atta", "Fortune", "Fortune Chakki Fresh Atta", "atta wheat flour", [("5 kg", 270, 240, 1)], 0),
    ("maida", "Daily Farm", "Maida (Refined Flour)", "maida", [("500 g", 35, 30, 1), ("1 kg", 60, 52, 1)], 0),
    ("besan", "Tata Sampann", "Tata Sampann Besan", "besan gram flour", [("500 g", 75, 68, 1), ("1 kg", 140, 125, 1)], 0),
    ("sooji", "Daily Farm", "Sooji / Rava (Bombay Rava)", "suji rava rawa sooji", [("500 g", 40, 34, 1), ("1 kg", 75, 64, 1)], 0),
    ("poha", "Daily Farm", "Poha - Thick (Avalakki)", "poha avalakki atukulu", [("500 g", 45, 38, 1)], 0),
    ("oats", "Quaker", "Quaker Oats", "oats", [("1 kg", 220, 199, 1)], 0),
    ("toor dal", "Tata Sampann", "Tata Sampann Unpolished Toor Dal (Arhar)", "toor arhar dal togari kandi", [("500 g", 105, 96, 1), ("1 kg", 205, 186, 1)], 0),
    ("toor dal", "Daily Farm", "Toor Dal (Arhar Dal)", "toor arhar dal", [("1 kg", 180, 160, 1)], 0),
    ("moong dal", "Tata Sampann", "Tata Sampann Moong Dal", "moong dal pesara hesaru", [("500 g", 95, 88, 1), ("1 kg", 185, 170, 1)], 0),
    ("masoor dal", "Daily Farm", "Masoor Dal (Red Lentil)", "masoor dal", [("500 g", 65, 58, 1), ("1 kg", 125, 110, 1)], 0),
    ("chana dal", "Tata Sampann", "Tata Sampann Chana Dal", "chana dal senaga kadale", [("500 g", 70, 64, 1), ("1 kg", 135, 122, 1)], 0),
    ("urad dal", "Daily Farm", "Urad Dal - Split (Uddina Bele)", "urad dal minapa ulundu", [("500 g", 85, 76, 1), ("1 kg", 165, 148, 1)], 0),
    ("rajma", "Daily Farm", "Rajma - Red", "rajma kidney beans", [("500 g", 95, 85, 1)], 0),
    ("kabuli chana", "Daily Farm", "Kabuli Chana (Chole)", "chole kabuli chana", [("500 g", 85, 75, 1), ("1 kg", 165, 145, 1)], 0),
    ("sugar", "Daily Farm", "Sugar (Cheeni)", "cheeni chini shakkar sakkare chakkera", [("1 kg", 50, 46, 1), ("5 kg", 240, 219, 1)], 0),
    (None, "Kellogg's", "Kellogg's Chocos - Sugar Coated", "cereal sugar", [("375 g", 190, 175, 1)], 1),
    ("jaggery", "Daily Farm", "Jaggery (Gud)", "gud gur bellam bella vellam", [("500 g", 60, 52, 1), ("1 kg", 110, 98, 1)], 0),
    ("salt", "Tata", "Tata Salt (Namak)", "namak uppu salt", [("1 kg", 28, 28, 1)], 0),
    ("turmeric powder", "Everest", "Everest Turmeric Powder (Haldi)", "haldi", [("100 g", 38, 36, 1), ("200 g", 72, 68, 1)], 0),
    ("red chilli powder", "Everest", "Everest Tikhalal Red Chilli Powder", "lal mirch", [("100 g", 52, 49, 1)], 0),
    ("cumin seeds", "Daily Farm", "Jeera (Cumin Seeds)", "jeera zeera", [("100 g", 60, 52, 1), ("200 g", 115, 99, 1)], 0),
    ("mustard seeds", "Daily Farm", "Mustard Seeds (Rai)", "rai sarson", [("100 g", 25, 22, 1)], 0),
    ("garam masala", "MDH", "MDH Garam Masala", "masala", [("100 g", 90, 85, 1)], 0),
    ("tamarind", "Daily Farm", "Tamarind (Imli)", "imli chintapandu hunase puli", [("200 g", 55, 48, 1)], 0),
    ("cooking oil", "Fortune", "Fortune Sunlite Refined Sunflower Oil", "tel oil refined sunflower", [("1 L", 175, 155, 1), ("5 L", 850, 760, 1)], 0),
    ("sunflower oil", "Freedom", "Freedom Refined Sunflower Oil", "sunflower oil tel", [("1 L", 165, 149, 1)], 0),
    ("groundnut oil", "Fortune", "Fortune Groundnut Oil", "groundnut moongfali oil", [("1 L", 230, 210, 1)], 0),
    ("mustard oil", "Fortune", "Fortune Kachi Ghani Mustard Oil", "sarson tel mustard", [("1 L", 190, 172, 1)], 0),
    ("peanuts", "Daily Farm", "Peanuts - Raw (Moongfali)", "moongfali", [("500 g", 90, 79, 1)], 0),
    ("almonds", "Daily Farm", "Almonds (Badam)", "badam", [("200 g", 220, 199, 1)], 0),
    ("cashews", "Daily Farm", "Cashews W320 (Kaju)", "kaju", [("200 g", 260, 235, 1)], 0),
    # ---- beverages, snacks, bakery
    ("tea", "Red Label", "Brooke Bond Red Label Tea", "chai patti tea", [("250 g", 150, 140, 1), ("500 g", 290, 270, 1)], 0),
    ("tea", "Tata", "Tata Tea Gold", "chai tea", [("500 g", 320, 295, 1)], 0),
    ("coffee", "Bru", "Bru Instant Coffee", "coffee kaapi", [("100 g", 220, 205, 1)], 0),
    ("coffee", "Daily Farm", "Filter Coffee Powder", "kaapi filter coffee", [("200 g", 180, 160, 1)], 0),
    ("biscuits", "Parle", "Parle-G Glucose Biscuits", "biscuit parle g", [("250 g", 25, 25, 1), ("800 g", 80, 78, 1)], 0),
    ("biscuits", "Britannia", "Britannia Good Day Cashew Cookies", "biscuit good day", [("200 g", 40, 38, 1)], 0),
    ("bhujia", "Haldiram's", "Haldiram's Aloo Bhujia", "namkeen bhujia", [("200 g", 55, 52, 1), ("400 g", 105, 99, 1)], 0),
    ("bread", "Britannia", "Britannia White Sandwich Bread", "bread double roti", [("400 g", 45, 45, 1)], 0),
    ("brown bread", "Britannia", "Britannia 100% Whole Wheat Brown Bread", "brown bread", [("400 g", 55, 55, 1)], 0),
    ("pav bread", "Modern", "Modern Ladi Pav", "pav bun", [("6 pcs", 35, 35, 1)], 0),
    ("noodles", "Maggi", "Maggi 2-Minute Masala Noodles", "maggi noodles", [("70 g", 14, 14, 1), ("280 g (Pack of 4)", 56, 54, 1), ("560 g (Pack of 8)", 112, 105, 1)], 0),
    ("noodles", "Yippee", "Sunfeast Yippee Magic Masala Noodles", "noodles", [("280 g (Pack of 4)", 60, 55, 1)], 0),
    ("jam", "Kissan", "Kissan Mixed Fruit Jam", "jam", [("200 g", 85, 80, 1)], 0),
    ("honey", "Dabur", "Dabur Honey", "honey shahad", [("250 g", 135, 120, 1)], 0),
    ("chocolate", "Cadbury", "Cadbury Dairy Milk Chocolate", "chocolate dairy milk", [("50 g", 50, 50, 1)], 0),
    ("soft drink", "Coca-Cola", "Coca-Cola Soft Drink", "coke cold drink", [("750 ml", 40, 40, 1), ("2 L", 95, 90, 1)], 0),
    ("soft drink", "Thums Up", "Thums Up Soft Drink", "cold drink", [("750 ml", 40, 40, 1)], 0),
    ("juice", "Real", "Real Fruit Power Mixed Fruit Juice", "juice", [("1 L", 130, 115, 1)], 0),
    ("water", "Bisleri", "Bisleri Packaged Drinking Water", "paani water", [("1 L", 20, 20, 1), ("5 L", 75, 70, 1)], 0),
    ("ice cream", "Amul", "Amul Vanilla Magic Ice Cream Tub", "ice cream", [("1 L", 230, 210, 1)], 0),
    ("potato chips", "Lay's", "Lay's India's Magic Masala Chips", "chips", [("52 g", 20, 20, 1)], 0),
    # ---- household & personal care
    ("bath soap", "Dove", "Dove Cream Beauty Bathing Bar", "soap sabun", [("125 g", 75, 70, 1), ("3 x 125 g", 210, 189, 1)], 0),
    ("bath soap", "Lifebuoy", "Lifebuoy Total 10 Soap", "soap sabun", [("4 x 100 g", 140, 125, 1)], 0),
    ("shampoo", "Clinic Plus", "Clinic Plus Strong & Long Shampoo", "shampoo", [("175 ml", 120, 110, 1)], 0),
    ("toothpaste", "Colgate", "Colgate Strong Teeth Toothpaste", "toothpaste manjan", [("100 g", 60, 56, 1), ("200 g", 115, 105, 1)], 0),
    ("toothbrush", "Colgate", "Colgate ZigZag Toothbrush", "brush", [("1 pc", 40, 35, 1)], 0),
    ("detergent powder", "Surf Excel", "Surf Excel Easy Wash Detergent Powder", "surf detergent washing powder", [("1 kg", 140, 132, 1), ("3 kg", 400, 370, 1)], 0),
    ("detergent powder", "Tide", "Tide Plus Double Power Detergent Powder", "detergent washing powder", [("1 kg", 125, 115, 1)], 0),
    ("dishwash bar", "Vim", "Vim Dishwash Bar", "bartan sabun dishwash", [("3 x 200 g", 60, 55, 1)], 0),
    ("dishwash liquid", "Vim", "Vim Dishwash Liquid Gel Lemon", "dishwash liquid", [("500 ml", 110, 99, 1)], 0),
    ("floor cleaner", "Lizol", "Lizol Disinfectant Floor Cleaner", "phenyl floor cleaner", [("500 ml", 115, 105, 1)], 0),
    ("toilet cleaner", "Harpic", "Harpic Power Plus Toilet Cleaner", "toilet cleaner", [("500 ml", 105, 96, 1)], 0),
    ("garbage bags", "Daily Farm", "Garbage Bags - Medium", "garbage bag dustbin", [("30 pcs", 99, 85, 1)], 0),
    ("agarbatti", "Cycle", "Cycle Three in One Agarbatti", "agarbatti incense", [("1 box", 60, 55, 1)], 0),
    ("broom", "Daily Farm", "Grass Broom (Jhadu)", "jhadu", [("1 pc", 120, 99, 1)], 0),
    ("matchbox", "Ship", "Ship Matchbox", "maachis", [("10 pcs", 20, 20, 1)], 0),
]


def _id(prefix: str, *parts: str) -> str:
    return prefix + hashlib.md5("|".join(parts).encode()).hexdigest()[:10]


def _build() -> list[dict]:
    products = []
    for canon, brand, name, tags, variants, promoted in SPEC:
        pid = _id("P", brand, name)
        variations = []
        for desc, mrp, price, stock in variants:
            variations.append({
                "spinId": _id("S", name, desc), "skuId": _id("K", name, desc),
                "quantityDescription": desc, "displayName": name, "brandName": brand,
                "price": {"mrp": mrp, "offerPrice": price},
                "isInStockAndAvailable": bool(stock),
            })
        products.append({
            "displayName": name, "brand": brand, "inStock": any(v[3] for v in variants),
            "isAvail": True, "productId": pid, "parentProductId": pid,
            "isPromoted": bool(promoted), "variations": variations,
            "_canon": canon, "_tags": tags,
        })
    return products


CATALOG = _build()
GO_TO = ["Nandini Toned Milk (Blue)", "Onion (Pyaz)", "Aashirvaad Shudh Chakki Atta", "Eggoz Farm Fresh White Eggs"]


def _public(p: dict) -> dict:
    return {k: v for k, v in copy.deepcopy(p).items() if not k.startswith("_")}


class MockInstamart:
    def __init__(self):
        self.cart: list[dict] = []
        self._by_spin = {v["spinId"]: (p, v) for p in CATALOG for v in p["variations"]}

    def call(self, tool: str, args: dict[str, Any]) -> dict:
        fn = getattr(self, f"_{tool}", None)
        if fn is None:
            raise NotImplementedError(f"mock has no tool {tool}")
        return fn(**args)

    def _get_addresses(self, **_):
        return {"addresses": [
            {"id": "addr_mock_home", "addressLine": "Home, 5th Block, Koramangala, Bengaluru", "phoneNumber": "XXXXXX1234", "addressTag": "Home"},
            {"id": "addr_mock_work", "addressLine": "Work, HSR Layout, Bengaluru", "phoneNumber": "XXXXXX1234", "addressTag": "Work"},
        ], "pagination": {"page": 1, "pageSize": 10, "total": 2, "totalPages": 1, "hasMore": False},
            "resolution": {"defaultAddressId": "addr_mock_home", "resolutionSource": "ranked_saved_address",
                           "needsUserClarification": True, "candidateAddressIds": ["addr_mock_home", "addr_mock_work"]}}

    def _search_products(self, query: str, offset: int = 0, **_):
        q = [t for t in re.findall(r"[a-z0-9]+", query.lower()) if len(t) > 1]
        if not q:
            return {"products": [], "nextOffset": ""}
        scored = []
        for p in CATALOG:
            hay = f"{p['displayName']} {p['brand']} {p['_tags']}".lower()
            words = set(re.findall(r"[a-z0-9]+", hay))
            hits = sum(1 for t in q if t in words)
            if hits:
                # Promoted items get a bump, like sponsored results do.
                scored.append((hits / len(q) + (0.35 if p["isPromoted"] else 0), p))
        scored.sort(key=lambda x: -x[0])
        page = [_public(p) for _, p in scored[offset:offset + 10]]
        return {"products": page, "nextOffset": str(offset + 10) if len(scored) > offset + 10 else ""}

    def _your_go_to_items(self, addressId: str = "", offset: int = 0, **_):
        return {"products": [_public(p) for p in CATALOG if p["displayName"] in GO_TO]}

    def _cart_view(self) -> dict:
        items, total = [], 0.0
        for line in self.cart:
            p, v = self._by_spin[line["spinId"]]
            price = v["price"]["offerPrice"]
            total += price * line["quantity"]
            items.append({"spinId": v["spinId"], "skuId": v["skuId"], "productId": p["productId"],
                          "itemName": p["displayName"], "itemVariant": v["quantityDescription"],
                          "quantity": line["quantity"], "isInStockAndAvailable": v["isInStockAndAvailable"],
                          "mrp": v["price"]["mrp"], "discountedFinalPrice": price * line["quantity"]})
        fee = 0 if total >= 199 or not items else 30
        return {"items": items, "cartTotalAmount": f"{total + fee:.0f}",
                "billBreakdown": {"lineItems": [{"label": "Item total", "value": f"{total:.0f}"},
                                                {"label": "Delivery fee", "value": f"{fee}"}],
                                  "toPay": {"label": "To pay", "value": f"{total + fee:.0f}"}}}

    def _update_cart(self, items: list[dict], **_):
        new = []
        for it in items:
            if it["spinId"] not in self._by_spin:
                raise ValueError(f"unknown spinId {it['spinId']}")
            if int(it.get("quantity", 1)) > 0:
                new.append({"spinId": it["spinId"], "skuId": it.get("skuId"), "quantity": int(it["quantity"])})
        self.cart = new
        return self._cart_view()

    def _get_cart(self, **_):
        return self._cart_view()

    def _clear_cart(self, **_):
        self.cart = []
        return {"cleared": True}
