"""Lexicon for romanized, code-mixed Indian grocery speech.

Covers Hindi/Hinglish plus a starter set of Telugu, Kannada and Tamil words,
because a Bengaluru shopping list rarely sticks to one language.

Everything here is plain data so it is easy to review and extend.
"""

from __future__ import annotations

# ---------------------------------------------------------------- numbers
# Word -> numeric value. Fractions are values, not multipliers:
# "aadha kilo" = 0.5 kg, "dedh litre" = 1.5 L, "pav kilo" = 0.25 kg.
NUMBER_WORDS: dict[str, float] = {
    # English
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "fifteen": 15, "twenty": 20, "half": 0.5, "quarter": 0.25, "a": 1, "an": 1,
    # Hindi
    "ek": 1, "do": 2, "teen": 3, "tin": 3, "char": 4, "chaar": 4,
    "paanch": 5, "panch": 5, "paach": 5, "chhe": 6, "che": 6, "chah": 6, "chhah": 6,
    "saat": 7, "sat": 7, "aath": 8, "nau": 9, "das": 10, "gyarah": 11,
    "barah": 12, "baarah": 12, "pandrah": 15, "bees": 20, "tees": 30,
    "pachas": 50, "pachaas": 50, "sau": 100,
    "aadha": 0.5, "adha": 0.5, "aadhi": 0.5, "adhi": 0.5, "aadhe": 0.5,
    "sawa": 1.25, "sava": 1.25, "dedh": 1.5, "derh": 1.5, "dhed": 1.5,
    "dhai": 2.5, "dhaai": 2.5, "dhaee": 2.5, "adhai": 2.5, "dhaayi": 2.5,
    # Telugu
    "okati": 1, "oka": 1, "rendu": 2, "moodu": 3, "mudu": 3, "naalugu": 4,
    "nalugu": 4, "aidu": 5, "aaru": 6, "edu": 7, "enimidi": 8, "tommidi": 9,
    "padi": 10, "ara": 0.5, "paavu": 0.25, "mukkalu": 0.75,
    # Kannada
    "ondu": 1, "eradu": 2, "mooru": 3, "naalku": 4, "elu": 7, "entu": 8,
    "ombattu": 9, "hattu": 10, "ardha": 0.5, "kaal": 0.25,
    # Tamil
    "onnu": 1, "oru": 1, "moonu": 3, "naalu": 4, "anju": 5, "ettu": 8,
    "pathu": 10, "arai": 0.5,
}

# "pav"/"paav" is a quarter only when a unit follows ("pav kilo").
# On its own it is bread (Mumbai pav). Handled in the parser.
QUARTER_IF_UNIT_FOLLOWS = {"pav", "paav", "paao", "pao"}

# "paune do" = 1.75: paune subtracts a quarter from the next number.
PAUNE = {"paune", "pone"}

# ---------------------------------------------------------------- units
# Surface form -> canonical unit.
UNIT_WORDS: dict[str, str] = {
    "kg": "kg", "kgs": "kg", "kilo": "kg", "kilos": "kg", "kilogram": "kg",
    "kilograms": "kg", "kilu": "kg", "kelo": "kg", "kgg": "kg",
    "g": "g", "gm": "g", "gms": "g", "gram": "g", "grams": "g", "gramm": "g",
    "grm": "g", "graam": "g",
    "l": "l", "ltr": "l", "ltrs": "l", "litre": "l", "litres": "l", "liter": "l",
    "liters": "l", "leetar": "l", "litar": "l",
    "ml": "ml", "mls": "ml",
    "packet": "pack", "packets": "pack", "pack": "pack", "packs": "pack",
    "pkt": "pack", "pkts": "pack", "paket": "pack", "pakit": "pack", "packetlu": "pack",
    "bottle": "bottle", "bottles": "bottle", "botal": "bottle", "botol": "bottle",
    "piece": "pc", "pieces": "pc", "pcs": "pc", "pc": "pc", "nag": "pc",
    "dabba": "box", "dibba": "box", "box": "box", "boxes": "box", "carton": "box",
    "dozen": "dozen", "darjan": "dozen", "dazan": "dozen", "dozens": "dozen",
    "bunch": "bunch", "gaddi": "bunch", "guccha": "bunch", "katta": "bunch",
    "jar": "jar", "can": "can", "cans": "can", "tin_can": "can",
    "bag": "bag", "thaili": "bag", "pouch": "pack", "sachet": "pack",
    "tray": "tray",
}

COUNT_UNITS = {"pack", "bottle", "box", "jar", "can", "bag", "tray", "bunch"}  # number of packs
PIECE_UNITS = {"pc", "dozen"}                                                 # number of pieces

# ---------------------------------------------------------------- size hints
SIZE_HINTS: dict[str, str] = {
    "bada": "large", "badi": "large", "bade": "large", "bara": "large",
    "big": "large", "large": "large", "family": "large", "jumbo": "large",
    "pedda": "large", "dodda": "large", "periya": "large",
    "chota": "small", "choti": "small", "chhota": "small", "chhoti": "small",
    "chote": "small", "small": "small", "mini": "small", "chinna": "small",
    "chikka": "small", "sanna": "small",
    "medium": "medium", "beech": "medium", "regular": "medium",
}

# ---------------------------------------------------------------- fillers
FILLERS = {
    "aur", "bhi", "chahiye", "chaiye", "chahie", "lena", "lelo", "le", "lo",
    "dena", "dedo", "de", "mangwa", "mangwado", "order", "karo", "kar", "kardo",
    "add", "daal", "daalo", "dalo", "please", "pls", "plz", "ka", "ki", "ke",
    "wala", "wali", "wale", "waala", "waali", "and", "also", "plus", "then",
    "phir", "bhai", "yaar", "na", "toh", "to", "hai", "hain", "mujhe", "humein",
    "hume", "ghar", "liye", "kuch", "thoda", "thodi", "zyada", "jyada", "sab",
    "bas", "bhaiya", "bhaiyya", "bhayya", "didi", "anna", "akka", "sir", "madam", "uncle", "aunty", "get", "me", "my", "for", "some", "of", "the", "need", "want", "buy",
    "send", "i", "we", "u", "you", "with", "in", "it", "is", "list", "cart",
    "into", "ok", "okay", "hmm", "umm", "uh", "like", "just", "ji", "abhi",
    # Telugu / Kannada / Tamil fillers
    "kavali", "kaavali", "konu", "techi", "pettu", "beku", "kodi", "thagondu",
    "venum", "vaangu", "kudu", "mariyu", "inka", "matte", "mattu", "um",
}

# Words that split one list into items.
SPLIT_WORDS = {"aur", "and", "plus", "phir", "then", "also", "mariyu", "inka", "matte", "mattu", "&"}

# ---------------------------------------------------------------- brands
BRANDS = [
    "Amul", "Mother Dairy", "Nandini", "Heritage", "Akshayakalpa", "Milky Mist",
    "Epigamia", "iD", "Aashirvaad", "Fortune", "Tata", "Tata Sampann", "Saffola",
    "Maggi", "Yippee", "Ching's", "Britannia", "Parle", "Sunfeast", "Haldiram's",
    "Lay's", "Kurkure", "Bingo", "Surf Excel", "Ariel", "Tide", "Rin", "Vim",
    "Colgate", "Pepsodent", "Dettol", "Lifebuoy", "Dove", "Santoor", "Bru",
    "Nescafe", "Red Label", "Taj Mahal", "Everest", "MDH", "Catch", "Patanjali",
    "Kissan", "Bournvita", "Horlicks", "Coca-Cola", "Pepsi", "Thums Up", "Sprite",
    "Paper Boat", "Real", "Tropicana", "Dabur", "Cadbury", "Dairy Milk", "Oreo",
    "Good Day", "Kellogg's", "Quaker", "Daawat", "India Gate", "Kohinoor",
    "24 Mantra", "Organic Tattva", "Gowardhan", "Country Delight", "Harpic",
    "Lizol", "Head & Shoulders", "Clinic Plus", "Sensodyne", "MTR", "Eastern",
    "Aachi", "Sakthi", "GRB", "Gold Winner", "Freedom", "Del Monte", "Veeba",
]

# Spoken spellings that map to a brand.
BRAND_ALIASES = {
    "amool": "Amul", "maggie": "Maggi", "magi": "Maggi", "mother": "Mother Dairy",
    "aashirwad": "Aashirvaad", "ashirvad": "Aashirvaad", "ashirwad": "Aashirvaad",
    "britania": "Britannia", "haldiram": "Haldiram's", "haldirams": "Haldiram's",
    "lays": "Lay's", "surf": "Surf Excel", "coke": "Coca-Cola", "thumsup": "Thums Up",
    "nescafe": "Nescafe", "bournvita": "Bournvita", "kelloggs": "Kellogg's",
    "dairymilk": "Dairy Milk", "tata": "Tata", "nandhini": "Nandini",
    "colget": "Colgate", "dettol": "Dettol", "parle-g": "Parle", "parleg": "Parle",
}

# Product lines that imply a product type even without the noun.
BRAND_LINES = {
    "taaza": "toned milk", "taza": "toned milk", "gold": None, "slim": "skimmed milk",
    "masti": "dahi", "parle-g": "biscuits", "parleg": "biscuits", "marie": "biscuits",
    "bourbon": "biscuits", "hide": None, "dairy milk": "chocolate",
}

# ---------------------------------------------------------------- items
# Surface term (any language, romanized) -> canonical English grocery term.
# Multi-word keys are matched first (longest match wins).
ITEM_SYNONYMS: dict[str, str] = {
    # vegetables (Hindi)
    "pyaaz": "onion", "pyaz": "onion", "pyaj": "onion", "piyaz": "onion",
    "piaz": "onion", "kanda": "onion", "kande": "onion", "onions": "onion",
    "aloo": "potato", "alu": "potato", "aaloo": "potato", "batata": "potato",
    "potatoes": "potato",
    "tamatar": "tomato", "tamater": "tomato", "tomatoes": "tomato", "tamaatar": "tomato",
    "adrak": "ginger", "lehsun": "garlic", "lahsun": "garlic", "lasun": "garlic",
    "hari mirch": "green chilli", "mirchi": "green chilli", "mirch": "green chilli",
    "green chillies": "green chilli", "chillies": "green chilli",
    "dhaniya": "coriander leaves", "dhania": "coriander leaves", "kothmir": "coriander leaves",
    "coriander": "coriander leaves", "hara dhaniya": "coriander leaves",
    "pudina": "mint leaves", "mint": "mint leaves",
    "kadi patta": "curry leaves", "curry patta": "curry leaves", "kadhi patta": "curry leaves",
    "nimbu": "lemon", "limbu": "lemon", "lemons": "lemon",
    "kheera": "cucumber", "khira": "cucumber", "kakdi": "cucumber",
    "gajar": "carrot", "carrots": "carrot",
    "bhindi": "lady finger", "okra": "lady finger", "ladies finger": "lady finger",
    "baingan": "brinjal", "baigan": "brinjal", "eggplant": "brinjal",
    "phool gobhi": "cauliflower", "gobhi": "cauliflower", "gobi": "cauliflower",
    "patta gobhi": "cabbage", "band gobhi": "cabbage", "patta gobi": "cabbage",
    "palak": "spinach", "methi": "methi leaves", "lauki": "bottle gourd",
    "doodhi": "bottle gourd", "ghiya": "bottle gourd", "karela": "bitter gourd",
    "shimla mirch": "capsicum", "simla mirch": "capsicum", "matar": "green peas",
    "mattar": "green peas", "peas": "green peas", "shakarkandi": "sweet potato",
    "mooli": "radish", "arbi": "colocasia", "kaddu": "pumpkin", "beans": "beans",
    "french beans": "beans", "sem": "beans", "mushroom": "mushroom", "mushrooms": "mushroom",
    "corn": "sweet corn", "bhutta": "sweet corn", "makka": "sweet corn",
    # fruits
    "kela": "banana", "kele": "banana", "bananas": "banana",
    "seb": "apple", "saib": "apple", "apples": "apple",
    "aam": "mango", "mangoes": "mango", "angoor": "grapes", "angur": "grapes",
    "santra": "orange", "santre": "orange", "narangi": "orange", "oranges": "orange",
    "papita": "papaya", "anaar": "pomegranate", "anar": "pomegranate",
    "tarbooz": "watermelon", "tarbuj": "watermelon", "chikoo": "sapota",
    "amrood": "guava", "nariyal": "coconut", "nariyal pani": "tender coconut",
    # dairy & eggs
    "doodh": "milk", "dudh": "milk", "dood": "milk",
    "dahi": "curd", "dahee": "curd", "yogurt": "curd", "yoghurt": "curd",
    "paneer": "paneer", "panir": "paneer",
    "makkhan": "butter", "makhan": "butter", "malai": "fresh cream",
    "cream": "fresh cream", "chaas": "buttermilk", "chhaas": "buttermilk",
    "mattha": "buttermilk", "lassi": "lassi", "cheese": "cheese", "ghee": "ghee",
    "ghi": "ghee", "khoya": "khoya",
    "anda": "eggs", "ande": "eggs", "andey": "eggs", "anday": "eggs", "egg": "eggs",
    # staples
    "chawal": "rice", "chaawal": "rice", "basmati": "basmati rice",
    "sona masoori": "sona masoori rice", "sona masuri": "sona masoori rice",
    "atta": "atta", "aata": "atta", "gehun ka atta": "atta", "wheat flour": "atta",
    "maida": "maida", "besan": "besan", "suji": "sooji", "sooji": "sooji",
    "rava": "sooji", "rawa": "sooji", "poha": "poha", "chiwda": "poha",
    "daliya": "dalia", "dalia": "dalia", "sabudana": "sabudana", "oats": "oats",
    "toor dal": "toor dal", "tur dal": "toor dal", "arhar dal": "toor dal",
    "arhar": "toor dal", "toor": "toor dal", "moong dal": "moong dal",
    "mung dal": "moong dal", "masoor dal": "masoor dal", "masur dal": "masoor dal",
    "chana dal": "chana dal", "urad dal": "urad dal", "udad dal": "urad dal",
    "rajma": "rajma", "kabuli chana": "kabuli chana", "chole": "kabuli chana",
    "chhole": "kabuli chana", "kala chana": "black chana", "dal": "toor dal",
    "daal": "toor dal",
    "cheeni": "sugar", "chini": "sugar", "shakkar": "sugar", "shakar": "sugar",
    "gud": "jaggery", "gur": "jaggery", "namak": "salt",
    "haldi": "turmeric powder", "turmeric": "turmeric powder",
    "lal mirch": "red chilli powder", "mirch powder": "red chilli powder",
    "red chilli": "red chilli powder", "dhaniya powder": "coriander powder",
    "jeera": "cumin seeds", "zeera": "cumin seeds", "rai": "mustard seeds",
    "sarson": "mustard seeds", "garam masala": "garam masala", "hing": "asafoetida",
    "elaichi": "cardamom", "laung": "cloves", "dalchini": "cinnamon",
    "kali mirch": "black pepper", "imli": "tamarind",
    "tel": "cooking oil", "sarson ka tel": "mustard oil", "sarson tel": "mustard oil",
    "refined": "sunflower oil", "sunflower": "sunflower oil",
    "groundnut oil": "groundnut oil", "moongfali tel": "groundnut oil",
    "moongfali": "peanuts", "mungfali": "peanuts", "badam": "almonds",
    "kaju": "cashews", "kishmish": "raisins", "akhrot": "walnuts",
    # beverages, snacks, bakery
    "chai patti": "tea", "chaipatti": "tea", "chai": "tea", "patti": "tea",
    "coffee": "coffee", "kaapi": "coffee", "kapi": "coffee",
    "biscuit": "biscuits", "biskut": "biscuits", "biscuits": "biscuits",
    "namkeen": "namkeen", "bhujia": "bhujia", "chips": "potato chips",
    "double roti": "bread", "bread": "bread", "ladi pav": "pav bread",
    "brown bread": "brown bread", "noodles": "noodles", "maggi": "noodles",
    "ketchup": "tomato ketchup", "sauce": "tomato ketchup", "jam": "jam",
    "honey": "honey", "shahad": "honey", "chocolate": "chocolate",
    "cold drink": "soft drink", "colddrink": "soft drink", "juice": "juice",
    "paani": "water", "pani": "water", "water": "water", "soda": "soda",
    "ice cream": "ice cream", "icecream": "ice cream",
    # household & personal care
    "sabun": "bath soap", "sabon": "bath soap", "soap": "bath soap",
    "shampoo": "shampoo", "toothpaste": "toothpaste", "manjan": "toothpaste",
    "brush": "toothbrush", "toothbrush": "toothbrush",
    "surf": "detergent powder", "detergent": "detergent powder",
    "washing powder": "detergent powder", "bartan sabun": "dishwash bar",
    "dishwash": "dishwash liquid", "jhadu": "broom", "pocha": "floor mop",
    "phenyl": "floor cleaner", "agarbatti": "agarbatti", "tissue": "tissues",
    "garbage bag": "garbage bags", "kachra thaili": "garbage bags",
    "maachis": "matchbox", "machis": "matchbox",
    # Telugu
    "ullipaya": "onion", "ullipayalu": "onion", "ullipaayalu": "onion",
    "ullipaaya": "onion", "erra gadda": "onion", "bangaladumpa": "potato",
    "bangaladumpalu": "potato", "aalugadda": "potato", "alugadda": "potato",
    "tamatalu": "tomato", "allam": "ginger", "vellulli": "garlic",
    "pachi mirapakaya": "green chilli", "mirapakaya": "green chilli",
    "mirapakayalu": "green chilli", "kottimeera": "coriander leaves",
    "karivepaku": "curry leaves", "nimmakaya": "lemon", "nimmakayalu": "lemon",
    "arati pandu": "banana", "aratipandlu": "banana", "arati pandlu": "banana",
    "paalu": "milk", "palu": "milk", "perugu": "curd", "guddu": "eggs",
    "gudlu": "eggs", "kodiguddu": "eggs", "kodi gudlu": "eggs",
    "biyyam": "rice", "uppu": "salt", "chakkera": "sugar", "panchadara": "sugar",
    "nune": "cooking oil", "kandi pappu": "toor dal", "kandipappu": "toor dal",
    "pesara pappu": "moong dal", "pesarapappu": "moong dal",
    "senaga pappu": "chana dal", "minapa pappu": "urad dal", "minappappu": "urad dal",
    "bellam": "jaggery", "chintapandu": "tamarind", "vankaya": "brinjal",
    "vankayalu": "brinjal", "bendakaya": "lady finger", "bendakayalu": "lady finger",
    "dosakaya": "cucumber", "carrot": "carrot",
    # Kannada
    "eerulli": "onion", "irulli": "onion", "aalugadde": "potato", "alugadde": "potato",
    "haalu": "milk", "halu": "milk", "mosaru": "curd", "motte": "eggs",
    "mottegalu": "eggs", "akki": "rice", "sakkare": "sugar", "enne": "cooking oil",
    "togari bele": "toor dal", "togaribele": "toor dal", "hesaru bele": "moong dal",
    "kadale bele": "chana dal", "uddina bele": "urad dal",
    "kottambari soppu": "coriander leaves", "kottambari": "coriander leaves",
    "karibevu": "curry leaves", "shunti": "ginger", "bellulli": "garlic",
    "nimbe hannu": "lemon", "nimbe": "lemon", "baale hannu": "banana",
    "balehannu": "banana", "bella": "jaggery", "menasinakai": "green chilli",
    "badanekai": "brinjal", "bende kai": "lady finger", "southekai": "cucumber",
    # Tamil
    "vengayam": "onion", "vengaayam": "onion", "urulai kizhangu": "potato",
    "urulaikizhangu": "potato", "urulai": "potato", "thakkali": "tomato",
    "paal": "milk", "thayir": "curd", "tayir": "curd", "muttai": "eggs",
    "arisi": "rice", "sakkarai": "sugar", "ennai": "cooking oil",
    "thuvaram paruppu": "toor dal", "thuvaram": "toor dal", "paruppu": "toor dal",
    "pasi paruppu": "moong dal", "kadalai paruppu": "chana dal",
    "ulundhu": "urad dal", "ulundu": "urad dal", "inji": "ginger",
    "poondu": "garlic", "pachai milagai": "green chilli", "milagai": "green chilli",
    "kothamalli": "coriander leaves", "karuveppilai": "curry leaves",
    "elumichai": "lemon", "vazhaipazham": "banana", "vellam": "jaggery",
    "kathirikai": "brinjal", "vendakkai": "lady finger",
}

# Canonical grocery vocabulary (used to normalize names for scoring).
CANON: set[str] = set(ITEM_SYNONYMS.values()) | {
    "toned milk", "full cream milk", "skimmed milk", "dahi", "biscuits", "chocolate",
}

# Canonical term -> Hindi word Swiggy often shows in brackets, e.g. "Onion (Pyaz)".
HINDI_DISPLAY = {
    "onion": "pyaz", "potato": "aloo", "tomato": "tamatar", "ginger": "adrak",
    "garlic": "lehsun", "coriander leaves": "dhaniya", "lady finger": "bhindi",
    "brinjal": "baingan", "cauliflower": "gobhi", "bottle gourd": "lauki",
}
