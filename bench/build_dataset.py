"""Dev set for the parse benchmark. Run to regenerate bench/dev.jsonl.

This set was written alongside the lexicon, so the rule parser has effectively
seen it. Use it for development and error analysis; report bench/test_blind.jsonl
(written separately, without access to the code) and your own recordings instead.

Each utterance has gold items: name (generic English term), brand, qty (value + unit), size_hint.
Tags let us slice results: language and the hard feature it tests.

Review note: the Telugu, Kannada and Tamil lines should be checked by a native speaker.
"""

import json
from pathlib import Path


def I(name, v=None, u=None, brand=None, size=None):
    return {"name": name, "brand": brand, "qty": ({"value": v, "unit": u} if v is not None else None),
            "size_hint": size}


D = []


def add(text, items, *tags):
    D.append({"id": f"u{len(D) + 1:03d}", "text": text, "tags": list(tags), "items": items})


# ---------------------------------------------------------------- Hinglish
add("do packet Amul Taaza, aadha kilo pyaaz, Maggi ka bada wala",
    [I("toned milk", 2, "pack", "Amul"), I("onion", 0.5, "kg"), I("noodles", brand="Maggi", size="large")], "hi", "brand", "fraction", "size_hint")
add("ek kilo aloo aur aadha kilo tamatar", [I("potato", 1, "kg"), I("tomato", 0.5, "kg")], "hi", "fraction")
add("pyaaz do kilo aloo teen kilo", [I("onion", 2, "kg"), I("potato", 3, "kg")], "hi", "postfix_qty", "no_sep")
add("1 dozen ande aur 500g paneer", [I("eggs", 1, "dozen"), I("paneer", 500, "g")], "hi", "digits", "dozen")
add("ek litre doodh, dahi bhi chahiye", [I("milk", 1, "l"), I("curd")], "hi", "filler")
add("pav kilo adrak aur ladi pav", [I("ginger", 0.25, "kg"), I("pav bread")], "hi", "fraction", "ambiguous")
add("paune do kilo tamatar", [I("tomato", 1.75, "kg")], "hi", "fraction")
add("dedh kilo chini, sawa kilo atta", [I("sugar", 1.5, "kg"), I("atta", 1.25, "kg")], "hi", "fraction")
add("teen nimbu, dhaniya, hari mirch 100 gram", [I("lemon", 3, "pc"), I("coriander leaves"), I("green chilli", 100, "g")], "hi", "postfix_qty")
add("brown bread aur amul butter chota wala", [I("brown bread"), I("butter", brand="Amul", size="small")], "hi", "brand", "size_hint")
add("Aashirvaad atta 5kg", [I("atta", 5, "kg", "Aashirvaad")], "hi", "brand", "postfix_qty")
add("bhaiya 2 kilo pyaaz bhej do aur ek packet namak", [I("onion", 2, "kg"), I("salt", 1, "pack")], "hi", "filler")
add("mujhe ek darjan kele chahiye", [I("banana", 1, "dozen")], "hi", "dozen", "filler")
add("dhai kilo chawal aur ek kilo toor dal", [I("rice", 2.5, "kg"), I("toor dal", 1, "kg")], "hi", "fraction")
add("aadha litre doodh aur ek packet bread", [I("milk", 0.5, "l"), I("bread", 1, "pack")], "hi", "fraction")
add("char ande, ek pav makkhan", [I("eggs", 4, "pc"), I("butter", 0.25, "kg")], "hi", "ambiguous")
add("do kilo aata, ek kilo cheeni, aadha kilo chai patti", [I("atta", 2, "kg"), I("sugar", 1, "kg"), I("tea", 0.5, "kg")], "hi", "multi")
add("200 gram jeera aur 100 gram haldi", [I("cumin seeds", 200, "g"), I("turmeric powder", 100, "g")], "hi", "digits")
add("ek bottle sarson ka tel", [I("mustard oil", 1, "bottle")], "hi", "multiword")
add("Fortune ka tel 1 litre", [I("cooking oil", 1, "l", "Fortune")], "hi", "brand", "postfix_qty")
add("do Dove sabun aur ek Colgate", [I("bath soap", 2, "pc", "Dove"), I("toothpaste", 1, "pc", "Colgate")], "hi", "brand")
add("Surf Excel 1 kg", [I("detergent powder", 1, "kg", "Surf Excel")], "hi", "brand")
add("bhindi aadha kilo, baingan pav kilo, lauki ek", [I("lady finger", 0.5, "kg"), I("brinjal", 0.25, "kg"), I("bottle gourd", 1, "pc")], "hi", "postfix_qty", "fraction")
add("gobhi ek, patta gobhi ek", [I("cauliflower", 1, "pc"), I("cabbage", 1, "pc")], "hi", "multiword")
add("palak, methi aur pudina", [I("spinach"), I("methi leaves"), I("mint leaves")], "hi", "multi")
add("shimla mirch 250 gram aur gajar aadha kilo", [I("capsicum", 250, "g"), I("carrot", 0.5, "kg")], "hi", "multiword", "postfix_qty")
add("ek kilo seb aur do darjan kele", [I("apple", 1, "kg"), I("banana", 2, "dozen")], "hi", "dozen")
add("angoor aadha kilo, anaar do", [I("grapes", 0.5, "kg"), I("pomegranate", 2, "pc")], "hi", "postfix_qty")
add("Nandini dahi bada wala", [I("curd", brand="Nandini", size="large")], "hi", "brand", "size_hint")
add("Amul Gold do packet", [I("full cream milk", 2, "pack", "Amul")], "hi", "brand", "line")
add("Maggi chaar packet", [I("noodles", 4, "pack", "Maggi")], "hi", "brand", "postfix_qty")
add("ek kilo besan aur aadha kilo suji", [I("besan", 1, "kg"), I("sooji", 0.5, "kg")], "hi", "fraction")
add("poha aadha kilo, moong dal ek kilo", [I("poha", 0.5, "kg"), I("moong dal", 1, "kg")], "hi", "postfix_qty")
add("rajma ek kilo aur chhole aadha kilo", [I("rajma", 1, "kg"), I("kabuli chana", 0.5, "kg")], "hi", "postfix_qty")
add("masoor dal, chana dal, urad dal sab aadha aadha kilo",
    [I("masoor dal", 0.5, "kg"), I("chana dal", 0.5, "kg"), I("urad dal", 0.5, "kg")], "hi", "distributive", "hard")
add("gud ek kilo", [I("jaggery", 1, "kg")], "hi", "postfix_qty")
add("lehsun 250 gram adrak 100 gram", [I("garlic", 250, "g"), I("ginger", 100, "g")], "hi", "no_sep", "postfix_qty")
add("ek malai ka packet aur do chaas", [I("fresh cream", 1, "pack"), I("buttermilk", 2, "pc")], "hi", "filler")
add("ghee aadha litre", [I("ghee", 0.5, "l")], "hi", "postfix_qty")
add("ek kilo paneer nahi, aadha kilo paneer", [I("paneer", 0.5, "kg")], "hi", "correction", "hard")
add("doodh do litre, dahi ek kilo, paneer 200 gram",
    [I("milk", 2, "l"), I("curd", 1, "kg"), I("paneer", 200, "g")], "hi", "postfix_qty", "multi")
add("thoda dhaniya aur kadi patta bhi daal do", [I("coriander leaves"), I("curry leaves")], "hi", "filler", "multiword")
add("ek nariyal", [I("coconut", 1, "pc")], "hi")
add("do Thums Up badi wali", [I("soft drink", 2, "bottle", "Thums Up", "large")], "hi", "brand", "size_hint")
add("Parle G ke do packet", [I("biscuits", 2, "pack", "Parle")], "hi", "brand")
add("Haldiram bhujia ek packet", [I("bhujia", 1, "pack", "Haldiram's")], "hi", "brand")
add("Lays do packet aur ek Kurkure", [I("potato chips", 2, "pack", "Lay's"), I("namkeen", 1, "pack", "Kurkure")], "hi", "brand")
add("Tata namak ek kilo", [I("salt", 1, "kg", "Tata")], "hi", "brand")
add("Red Label chai patti 250 gram", [I("tea", 250, "g", "Red Label")], "hi", "brand", "multiword")
add("Bru coffee chota wala", [I("coffee", brand="Bru", size="small")], "hi", "brand", "size_hint")
add("bartan sabun aur jhadu", [I("dishwash bar"), I("broom")], "hi", "household")
add("Vim bar teen", [I("dishwash bar", 3, "pc", "Vim")], "hi", "brand", "postfix_qty")
add("agarbatti ek dabba, maachis ek", [I("agarbatti", 1, "box"), I("matchbox", 1, "pc")], "hi", "household")
add("Harpic ek bottle aur Lizol ek", [I("toilet cleaner", 1, "bottle", "Harpic"), I("floor cleaner", 1, "pc", "Lizol")], "hi", "brand", "household")
add("kachra thaili ek packet", [I("garbage bags", 1, "pack")], "hi", "household", "multiword")
add("ek kilo pyaaz ek kilo aloo ek kilo tamatar", [I("onion", 1, "kg"), I("potato", 1, "kg"), I("tomato", 1, "kg")], "hi", "no_sep")
add("pyaaz aloo tamatar sab ek ek kilo", [I("onion", 1, "kg"), I("potato", 1, "kg"), I("tomato", 1, "kg")], "hi", "distributive", "hard")
add("chaar kele aur do seb", [I("banana", 4, "pc"), I("apple", 2, "pc")], "hi")
add("matar aadha kilo aur ek bhutta", [I("green peas", 0.5, "kg"), I("sweet corn", 1, "pc")], "hi")
add("India Gate basmati 5 kilo", [I("basmati rice", 5, "kg", "India Gate")], "hi", "brand")
add("kaju 200 gram, badam 200 gram, kishmish 100 gram",
    [I("cashews", 200, "g"), I("almonds", 200, "g"), I("raisins", 100, "g")], "hi", "postfix_qty")
add("ek Dairy Milk aur do Oreo", [I("chocolate", 1, "pc", "Dairy Milk"), I("biscuits", 2, "pack", "Oreo")], "hi", "brand")
add("Kissan ketchup bada", [I("tomato ketchup", brand="Kissan", size="large")], "hi", "brand", "size_hint")
add("shahad ek bottle", [I("honey", 1, "bottle")], "hi")
add("das ande", [I("eggs", 10, "pc")], "hi")
add("teen packet doodh aur ek dahi ka dabba", [I("milk", 3, "pack"), I("curd", 1, "box")], "hi")
add("imli aur gud", [I("tamarind"), I("jaggery")], "hi")
add("hing ka chota dabba", [I("asafoetida", 1, "box", size="small")], "hi", "size_hint")
add("garam masala ek packet MDH", [I("garam masala", 1, "pack", "MDH")], "hi", "brand", "postfix_brand")
add("2 litre Coke", [I("soft drink", 2, "l", "Coca-Cola")], "hi", "brand", "alias")
add("paani ki do bottle", [I("water", 2, "bottle")], "hi")
add("ek bada tarbooz", [I("watermelon", 1, "pc", size="large")], "hi", "size_hint")
add("papita ek, chikoo aadha kilo", [I("papaya", 1, "pc"), I("sapota", 0.5, "kg")], "hi")
add("mooli do, kaddu aadha kilo", [I("radish", 2, "pc"), I("pumpkin", 0.5, "kg")], "hi")
add("kheera teen aur nimbu chaar", [I("cucumber", 3, "pc"), I("lemon", 4, "pc")], "hi", "postfix_qty")
add("ek kilo moongfali", [I("peanuts", 1, "kg")], "hi")
add("chai patti khatam ho gayi, ek packet le aao", [I("tea", 1, "pack")], "hi", "filler", "hard")
add("Amul Taaza ek litre aur Amul butter 100 gram", [I("toned milk", 1, "l", "Amul"), I("butter", 100, "g", "Amul")], "hi", "brand")
add("double roti aur anda", [I("bread"), I("eggs")], "hi", "multiword")
add("1.5 kg chicken nahi chahiye, sirf paneer 500 gm", [I("paneer", 500, "g")], "hi", "negation", "hard")
add("sabudana 250 gram, daliya aadha kilo", [I("sabudana", 250, "g"), I("dalia", 0.5, "kg")], "hi")
add("ek ice cream family pack", [I("ice cream", 1, "pack", size="large")], "hi", "size_hint")
add("Tide ka 1 kilo wala packet", [I("detergent powder", 1, "kg", "Tide")], "hi", "brand")
add("toothbrush do aur shampoo ek", [I("toothbrush", 2, "pc"), I("shampoo", 1, "pc")], "hi", "household")

# ---------------------------------------------------------------- Telugu-English
add("rendu packets paalu, ara kilo ullipayalu", [I("milk", 2, "pack"), I("onion", 0.5, "kg")], "te", "fraction")
add("oka kilo bangaladumpalu, ara kilo tomatoes", [I("potato", 1, "kg"), I("tomato", 0.5, "kg")], "te", "fraction")
add("kandi pappu oka kilo, pesara pappu ara kilo", [I("toor dal", 1, "kg"), I("moong dal", 0.5, "kg")], "te", "postfix_qty")
add("perugu oka packet, paalu rendu litres kavali", [I("curd", 1, "pack"), I("milk", 2, "l")], "te", "filler")
add("dozen gudlu", [I("eggs", 1, "dozen")], "te", "dozen")
add("biyyam aidu kilos", [I("rice", 5, "kg")], "te", "postfix_qty")
add("uppu, chakkera oka kilo", [I("salt"), I("sugar", 1, "kg")], "te", "hard")
add("allam paavu kilo, vellulli paavu kilo", [I("ginger", 0.25, "kg"), I("garlic", 0.25, "kg")], "te", "fraction")
add("kottimeera, karivepaku, pachi mirapakayalu", [I("coriander leaves"), I("curry leaves"), I("green chilli")], "te", "multi")
add("nimmakayalu aaru", [I("lemon", 6, "pc")], "te", "postfix_qty")
add("arati pandlu oka dozen", [I("banana", 1, "dozen")], "te", "dozen")
add("nune oka litre, bellam ara kilo", [I("cooking oil", 1, "l"), I("jaggery", 0.5, "kg")], "te")
add("Heritage paalu rendu packets", [I("milk", 2, "pack", "Heritage")], "te", "brand")
add("vankayalu ara kilo, bendakayalu ara kilo", [I("brinjal", 0.5, "kg"), I("lady finger", 0.5, "kg")], "te")
add("chintapandu oka packet techi pettu", [I("tamarind", 1, "pack")], "te", "filler")

# ---------------------------------------------------------------- Kannada-English
add("eradu kg eerulli mattu ondu litre haalu", [I("onion", 2, "kg"), I("milk", 1, "l")], "kn")
add("Nandini haalu eradu packet", [I("milk", 2, "pack", "Nandini")], "kn", "brand")
add("mosaru ondu kg", [I("curd", 1, "kg")], "kn", "postfix_qty")
add("togari bele ardha kilo, hesaru bele ardha kilo", [I("toor dal", 0.5, "kg"), I("moong dal", 0.5, "kg")], "kn", "fraction")
add("akki hattu kilo beku", [I("rice", 10, "kg")], "kn", "filler")
add("kottambari soppu mattu karibevu", [I("coriander leaves"), I("curry leaves")], "kn", "multiword")
add("aalugadde ondu kilo, tomato ardha kilo", [I("potato", 1, "kg"), I("tomato", 0.5, "kg")], "kn")
add("motte aaru", [I("eggs", 6, "pc")], "kn", "postfix_qty")
add("sakkare ondu kilo, bella kaal kilo", [I("sugar", 1, "kg"), I("jaggery", 0.25, "kg")], "kn", "fraction")
add("baale hannu ondu dozen", [I("banana", 1, "dozen")], "kn", "dozen")
add("shunti mattu bellulli kaal kilo", [I("ginger"), I("garlic", 0.25, "kg")], "kn", "hard")
add("enne ondu litre kodi", [I("cooking oil", 1, "l")], "kn", "filler")

# ---------------------------------------------------------------- Tamil-English
add("oru kilo vengayam, rendu litre paal", [I("onion", 1, "kg"), I("milk", 2, "l")], "ta")
add("thakkali arai kilo, urulai kizhangu oru kilo", [I("tomato", 0.5, "kg"), I("potato", 1, "kg")], "ta", "postfix_qty")
add("thayir oru packet venum", [I("curd", 1, "pack")], "ta", "filler")
add("muttai pathu", [I("eggs", 10, "pc")], "ta", "postfix_qty")
add("arisi anju kilo, thuvaram paruppu oru kilo", [I("rice", 5, "kg"), I("toor dal", 1, "kg")], "ta")
add("inji, poondu, pachai milagai", [I("ginger"), I("garlic"), I("green chilli")], "ta", "multi")
add("kothamalli and karuveppilai", [I("coriander leaves"), I("curry leaves")], "ta")
add("ennai oru litre, sakkarai oru kilo", [I("cooking oil", 1, "l"), I("sugar", 1, "kg")], "ta")
add("vazhaipazham oru dozen", [I("banana", 1, "dozen")], "ta", "dozen")
add("elumichai naalu", [I("lemon", 4, "pc")], "ta", "postfix_qty")

# ---------------------------------------------------------------- Indian English
add("2 litres of milk and a dozen eggs", [I("milk", 2, "l"), I("eggs", 1, "dozen")], "en")
add("half kg onions, 1 kg potatoes, 250 g green chillies",
    [I("onion", 0.5, "kg"), I("potato", 1, "kg"), I("green chilli", 250, "g")], "en", "fraction")
add("one pack of brown bread and two packs of Amul butter",
    [I("brown bread", 1, "pack"), I("butter", 2, "pack", "Amul")], "en", "brand")
add("5 kg atta, 1 litre sunflower oil", [I("atta", 5, "kg"), I("sunflower oil", 1, "l")], "en", "digits")
add("get me some curd and paneer", [I("curd"), I("paneer")], "en", "filler")
add("big pack of Surf Excel", [I("detergent powder", 1, "pack", "Surf Excel", "large")], "en", "brand", "size_hint")
add("3 Maggi, 2 Coke 750ml", [I("noodles", 3, "pc", "Maggi"), I("soft drink", 2, "pc", "Coca-Cola")], "en", "brand", "hard")
add("1kg tomatoes 1kg onions 500g ginger", [I("tomato", 1, "kg"), I("onion", 1, "kg"), I("ginger", 500, "g")], "en", "no_sep", "digits")

if __name__ == "__main__":
    out = Path(__file__).with_name("dev.jsonl")
    with out.open("w") as f:
        for d in D:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    print(f"wrote {len(D)} utterances, {sum(len(d['items']) for d in D)} items -> {out}")
