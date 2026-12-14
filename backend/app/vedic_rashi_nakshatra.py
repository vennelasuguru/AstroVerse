"""Complete Vedic Rashi & Nakshatra Calculation System.

Implements:
1. Complete 12 Rashi Database
2. Complete 27 Nakshatra & 108 Pada Database
3. Method A: Nama Rashi (Name-based calculation ONLY — never Nama Nakshatra)
4. Method B: Janma Nakshatra, Pada & Janma Rashi via Swiss Ephemeris (pyswisseph, SIDM_LAHIRI)
5. Method C: Combined Calculation & Comparison
"""

from datetime import date, datetime, time, timezone
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import swisseph as swe

from app.locations import geocode_structured_place, historical_timezone_info, timezone_for_coords

# ---------------------------------------------------------------------------
# 1. COMPLETE 12 RASHI DATABASE
# ---------------------------------------------------------------------------

RASHI_DB = [
    {
        "number": 1,
        "index": 0,
        "slug": "mesha",
        "sanskrit": "Mesha",
        "english": "Aries",
        "telugu": "మేషం",
        "hindi": "मेष",
        "symbol": "♈",
        "lord": "Mars",
        "element": "Fire",
        "start_deg": 0.0,
        "end_deg": 30.0,
        "starting_syllables": ["Chu", "Che", "Cho", "La", "Li", "Lu", "Le", "Lo", "A"],
    },
    {
        "number": 2,
        "index": 1,
        "slug": "vrishabha",
        "sanskrit": "Vrishabha",
        "english": "Taurus",
        "telugu": "వృషభం",
        "hindi": "वृषभ",
        "symbol": "♉",
        "lord": "Venus",
        "element": "Earth",
        "start_deg": 30.0,
        "end_deg": 60.0,
        "starting_syllables": ["I", "Ee", "U", "Oo", "E", "Ae", "O", "Va/Wa", "Vi/Wi", "Vu/Wu", "Ve/We", "Vo/Wo"],
    },
    {
        "number": 3,
        "index": 2,
        "slug": "mithuna",
        "sanskrit": "Mithuna",
        "english": "Gemini",
        "telugu": "మిథునం",
        "hindi": "मिथुन",
        "symbol": "♊",
        "lord": "Mercury",
        "element": "Air",
        "start_deg": 60.0,
        "end_deg": 90.0,
        "starting_syllables": ["Ka", "Ki", "Ku", "Gha", "Nga", "Chha", "Ke", "Ko", "Ha"],
    },
    {
        "number": 4,
        "index": 3,
        "slug": "karka",
        "sanskrit": "Karka",
        "english": "Cancer",
        "telugu": "కర్కాటకం",
        "hindi": "कर्क",
        "symbol": "♋",
        "lord": "Moon",
        "element": "Water",
        "start_deg": 90.0,
        "end_deg": 120.0,
        "starting_syllables": ["Hi", "Hu", "He", "Ho", "Da (Soft)", "Di (Soft)", "Du (Soft)", "De (Soft)", "Do (Soft)"],
    },
    {
        "number": 5,
        "index": 4,
        "slug": "simha",
        "sanskrit": "Simha",
        "english": "Leo",
        "telugu": "సింహం",
        "hindi": "सिंह",
        "symbol": "♌",
        "lord": "Sun",
        "element": "Fire",
        "start_deg": 120.0,
        "end_deg": 150.0,
        "starting_syllables": ["Ma", "Mi", "Mu", "Me", "Mo", "Ta (Hard)", "Ti (Hard)", "Tu (Hard)", "Te (Hard)"],
    },
    {
        "number": 6,
        "index": 5,
        "slug": "kanya",
        "sanskrit": "Kanya",
        "english": "Virgo",
        "telugu": "కన్య",
        "hindi": "कन्या",
        "symbol": "♍",
        "lord": "Mercury",
        "element": "Earth",
        "start_deg": 150.0,
        "end_deg": 180.0,
        "starting_syllables": ["To (Hard)", "Pa", "Pi", "Pu", "Sha", "Na (Hard)", "Tha (Hard)", "Pe", "Po"],
    },
    {
        "number": 7,
        "index": 6,
        "slug": "tula",
        "sanskrit": "Tula",
        "english": "Libra",
        "telugu": "తుల",
        "hindi": "तुला",
        "symbol": "♎",
        "lord": "Venus",
        "element": "Air",
        "start_deg": 180.0,
        "end_deg": 210.0,
        "starting_syllables": ["Ra", "Ri", "Ru", "Re", "Ro", "Ta (Soft)", "Ti (Soft)", "Tu (Soft)", "Te (Soft)"],
    },
    {
        "number": 8,
        "index": 7,
        "slug": "vrishchika",
        "sanskrit": "Vrishchika",
        "english": "Scorpio",
        "telugu": "వృశ్చికం",
        "hindi": "वृश्चिक",
        "symbol": "♏",
        "lord": "Mars",
        "element": "Water",
        "start_deg": 210.0,
        "end_deg": 240.0,
        "starting_syllables": ["To (Soft)", "Na (Soft)", "Ni", "Nu", "Ne", "No", "Ya", "Yi", "Yu"],
    },
    {
        "number": 9,
        "index": 8,
        "slug": "dhanu",
        "sanskrit": "Dhanu",
        "english": "Sagittarius",
        "telugu": "ధనుస్సు",
        "hindi": "धनु",
        "symbol": "♐",
        "lord": "Jupiter",
        "element": "Fire",
        "start_deg": 240.0,
        "end_deg": 270.0,
        "starting_syllables": ["Ye", "Yo", "Bha", "Bhi", "Bhu", "Dha", "Pha/Fa", "Dha (Hard)", "Bhe"],
    },
    {
        "number": 10,
        "index": 9,
        "slug": "makara",
        "sanskrit": "Makara",
        "english": "Capricorn",
        "telugu": "మకరం",
        "hindi": "मकर",
        "symbol": "♑",
        "lord": "Saturn",
        "element": "Earth",
        "start_deg": 270.0,
        "end_deg": 300.0,
        "starting_syllables": ["Bho", "Ja", "Ji", "Ju/Khi", "Je/Khu", "Jo/Khe", "Kha/Kho", "Ga", "Gi"],
    },
    {
        "number": 11,
        "index": 10,
        "slug": "kumbha",
        "sanskrit": "Kumbha",
        "english": "Aquarius",
        "telugu": "కుంభం",
        "hindi": "कुंभ",
        "symbol": "♒",
        "lord": "Saturn",
        "element": "Air",
        "start_deg": 300.0,
        "end_deg": 330.0,
        "starting_syllables": ["Gu", "Ge", "Go", "Sa", "Si", "Su", "Se", "So", "Da (Hard)"],
    },
    {
        "number": 12,
        "index": 11,
        "slug": "meena",
        "sanskrit": "Meena",
        "english": "Pisces",
        "telugu": "మీనం",
        "hindi": "मीन",
        "symbol": "♓",
        "lord": "Jupiter",
        "element": "Water",
        "start_deg": 330.0,
        "end_deg": 360.0,
        "starting_syllables": ["Di (Hard)", "Du (Hard)", "Tha (Soft)/Gya", "Jha", "Nya", "De (Hard)", "Do (Hard)", "Cha", "Chi"],
    },
]

# ---------------------------------------------------------------------------
# 2. COMPLETE 27 NAKSHATRA & 108 PADA DATABASE
# ---------------------------------------------------------------------------

_NAK_RAW = [
    ("Ashwini", "Ketu", ["Chu", "Che", "Cho", "La"]),
    ("Bharani", "Venus", ["Li", "Lu", "Le", "Lo"]),
    ("Krittika", "Sun", ["A", "I", "U", "E"]),
    ("Rohini", "Moon", ["O", "Va", "Vi", "Vu"]),
    ("Mrigashira", "Mars", ["Ve", "Vo", "Ka", "Ki"]),
    ("Ardra", "Rahu", ["Ku", "Gha", "Nga", "Chha"]),
    ("Punarvasu", "Jupiter", ["Ke", "Ko", "Ha", "Hi"]),
    ("Pushya", "Saturn", ["Hu", "He", "Ho", "Da (Soft)"]),
    ("Ashlesha", "Mercury", ["Di (Soft)", "Du (Soft)", "De (Soft)", "Do (Soft)"]),
    ("Magha", "Ketu", ["Ma", "Mi", "Mu", "Me"]),
    ("Purva Phalguni", "Venus", ["Mo", "Ta (Hard)", "Ti (Hard)", "Tu (Hard)"]),
    ("Uttara Phalguni", "Sun", ["Te (Hard)", "To (Hard)", "Pa", "Pi"]),
    ("Hasta", "Moon", ["Pu", "Sha", "Na (Hard)", "Tha (Hard)"]),
    ("Chitra", "Mars", ["Pe", "Po", "Ra", "Ri"]),
    ("Swati", "Rahu", ["Ru", "Re", "Ro", "Ta (Soft)"]),
    ("Vishakha", "Jupiter", ["Ti (Soft)", "Tu (Soft)", "Te (Soft)", "To (Soft)"]),
    ("Anuradha", "Saturn", ["Na (Soft)", "Ni", "Nu", "Ne"]),
    ("Jyeshtha", "Mercury", ["No", "Ya", "Yi", "Yu"]),
    ("Moola", "Ketu", ["Ye", "Yo", "Bha", "Bhi"]),
    ("Purva Ashadha", "Venus", ["Bhu", "Dha", "Pha", "Dha (Hard)"]),
    ("Uttara Ashadha", "Sun", ["Bhe", "Bho", "Ja", "Ji"]),
    ("Shravana", "Moon", ["Khi", "Khu", "Khe", "Kho"]),
    ("Dhanishta", "Mars", ["Ga", "Gi", "Gu", "Ge"]),
    ("Shatabhisha", "Rahu", ["Go", "Sa", "Si", "Su"]),
    ("Purva Bhadrapada", "Jupiter", ["Se", "So", "Da (Hard)", "Di (Hard)"]),
    ("Uttara Bhadrapada", "Saturn", ["Du (Hard)", "Tha (Soft)", "Jha", "Nya"]),
    ("Revati", "Mercury", ["De (Hard)", "Do (Hard)", "Cha", "Chi"]),
]

NAK_SPAN = 360.0 / 27.0   # 13°20'
PADA_SPAN = 360.0 / 108.0  # 3°20'


def _build_nakshatra_db() -> tuple[list[dict], list[dict]]:
    nakshatras: list[dict] = []
    all_padas: list[dict] = []
    for idx, (name, lord, syllables) in enumerate(_NAK_RAW):
        nak_start = idx * NAK_SPAN
        nak_end = (idx + 1) * NAK_SPAN
        padas = []
        rashi_indices_seen = []
        for p_idx in range(4):
            p_start = nak_start + p_idx * PADA_SPAN
            p_end = p_start + PADA_SPAN
            mid_lon = p_start + (PADA_SPAN / 2.0)
            rashi_idx = int(mid_lon // 30.0) % 12
            rashi = RASHI_DB[rashi_idx]
            if rashi_idx not in rashi_indices_seen:
                rashi_indices_seen.append(rashi_idx)
            pada_entry = {
                "nakshatra_number": idx + 1,
                "nakshatra": name,
                "nakshatra_lord": lord,
                "pada": p_idx + 1,
                "syllable": syllables[p_idx],
                "start_deg": round(p_start, 6),
                "end_deg": round(p_end, 6),
                "rashi_index": rashi_idx,
                "rashi": rashi["sanskrit"],
                "rashi_english": rashi["english"],
                "rashi_lord": rashi["lord"],
            }
            padas.append(pada_entry)
            all_padas.append(pada_entry)

        nakshatras.append(
            {
                "number": idx + 1,
                "index": idx,
                "name": name,
                "lord": lord,
                "start_deg": round(nak_start, 6),
                "end_deg": round(nak_end, 6),
                "spans_two_rashis": len(rashi_indices_seen) > 1,
                "rashis": [RASHI_DB[ri]["sanskrit"] for ri in rashi_indices_seen],
                "padas": padas,
            }
        )
    return nakshatras, all_padas


NAKSHATRA_DB, PADA_DB = _build_nakshatra_db()

# ---------------------------------------------------------------------------
# 3. NAMA RASHI SYLLABLE & PHONETIC MAPPING (METHOD A)
# ---------------------------------------------------------------------------

# Canonical syllable key -> (Rashi index 0..11, Display Label)
SYLLABLE_TO_RASHI: dict[str, tuple[int, str]] = {
    # 1. Mesha
    "chu": (0, "Chu (చు / चु)"),
    "che": (0, "Che (చె / चे)"),
    "cho": (0, "Cho (చొ / चो)"),
    "la": (0, "La (ల / ल)"),
    "li": (0, "Li (లి / लि)"),
    "lu": (0, "Lu (లు / लु)"),
    "le": (0, "Le (లె / ले)"),
    "lo": (0, "Lo (లొ / लो)"),
    "a": (0, "A (అ/ఆ / अ/आ)"),
    # 2. Vrishabha
    "i": (1, "I / Ee (ఇ/ఈ / इ/ई)"),
    "u": (1, "U / Oo (ఉ/ఊ / उ/ऊ)"),
    "e": (1, "E / Ae (ఎ/ఏ / ए)"),
    "o": (1, "O (ఒ/ఓ / ओ)"),
    "va": (1, "Va / Wa (వ / व)"),
    "vi": (1, "Vi / Wi (వి / वि)"),
    "vu": (1, "Vu / Wu (వు / वु)"),
    "ve": (1, "Ve / We (వె / वे)"),
    "vo": (1, "Vo / Wo (వొ / वो)"),
    # 3. Mithuna
    "ka": (2, "Ka (క / क)"),
    "ki": (2, "Ki (కి / कि)"),
    "ku": (2, "Ku (కు / कु)"),
    "gha": (2, "Gha (ఘ / घ)"),
    "nga": (2, "Nga (ఙ / ङ)"),
    "chha": (2, "Chha (ఛ / छ)"),
    "ke": (2, "Ke (కె / के)"),
    "ko": (2, "Ko (కొ / को)"),
    "ha": (2, "Ha (హ / ह)"),
    # 4. Karka
    "hi": (3, "Hi (హి / हि)"),
    "hu": (3, "Hu (హు / हु)"),
    "he": (3, "He (హె / हे)"),
    "ho": (3, "Ho (హొ / हो)"),
    "da_soft": (3, "Da — Soft Dental (ద / द)"),
    "di_soft": (3, "Di — Soft Dental (ది / दि)"),
    "du_soft": (3, "Du — Soft Dental (దు / दु)"),
    "de_soft": (3, "De — Soft Dental (దె / दे)"),
    "do_soft": (3, "Do — Soft Dental (దొ / दो)"),
    # 5. Simha
    "ma": (4, "Ma (మ / म)"),
    "mi": (4, "Mi (మి / मि)"),
    "mu": (4, "Mu (ము / मु)"),
    "me": (4, "Me (మె / मे)"),
    "mo": (4, "Mo (మొ / मो)"),
    "ta_hard": (4, "Ta — Hard Retroflex (ట / ट)"),
    "ti_hard": (4, "Ti — Hard Retroflex (టి / टि)"),
    "tu_hard": (4, "Tu — Hard Retroflex (టు / टु)"),
    "te_hard": (4, "Te — Hard Retroflex (టె / टे)"),
    # 6. Kanya
    "to_hard": (5, "To — Hard Retroflex (టొ / टो)"),
    "pa": (5, "Pa (ప / प)"),
    "pi": (5, "Pi (పి / पि)"),
    "pu": (5, "Pu (పు / पु)"),
    "sha": (5, "Sha (ష/శ / ष/श)"),
    "na_hard": (5, "Na — Retroflex (ణ / ण)"),
    "tha_hard": (5, "Tha — Hard Retroflex (ఠ / ठ)"),
    "pe": (5, "Pe (పె / पे)"),
    "po": (5, "Po (పొ / पो)"),
    # 7. Tula
    "ra": (6, "Ra (ర / र)"),
    "ri": (6, "Ri (రి / रि)"),
    "ru": (6, "Ru (రు / रु)"),
    "re": (6, "Re (రె / रे)"),
    "ro": (6, "Ro (రొ / रो)"),
    "ta_soft": (6, "Ta — Soft Dental (త / त)"),
    "ti_soft": (6, "Ti — Soft Dental (తి / ति)"),
    "tu_soft": (6, "Tu — Soft Dental (तु / తు)"),
    "te_soft": (6, "Te — Soft Dental (తె / ते)"),
    # 8. Vrishchika
    "to_soft": (7, "To — Soft Dental (తొ / तो)"),
    "na_soft": (7, "Na — Soft Dental (న / न)"),
    "ni": (7, "Ni (ని / नि)"),
    "nu": (7, "Nu (ను / नु)"),
    "ne": (7, "Ne (నె / ने)"),
    "no": (7, "No (నొ / नो)"),
    "ya": (7, "Ya (య / य)"),
    "yi": (7, "Yi (యి / यि)"),
    "yu": (7, "Yu (యు / यु)"),
    # 9. Dhanu
    "ye": (8, "Ye (యె / ये)"),
    "yo": (8, "Yo (యొ / यो)"),
    "bha": (8, "Bha (భ / भ)"),
    "bhi": (8, "Bhi (భి / भि)"),
    "bhu": (8, "Bhu (భు / भु)"),
    "dha": (8, "Dha — Soft Dental (ధ / ध)"),
    "pha": (8, "Pha / Fa (ఫ / फ)"),
    "dha_hard": (8, "Dha — Hard Retroflex (ఢ / ढ)"),
    "bhe": (8, "Bhe (భె / भे)"),
    # 10. Makara
    "bho": (9, "Bho (భొ / भो)"),
    "ja": (9, "Ja (జ / ज)"),
    "ji": (9, "Ji (జి / जि)"),
    "ju": (9, "Ju / Khi (జు/ఖి / जु/खि)"),
    "je": (9, "Je / Khu (జె/ఖు / जे/खु)"),
    "jo": (9, "Jo / Khe (జొ/ఖె / जो/खे)"),
    "kha": (9, "Kha / Kho (ఖ/ఖొ / ख/खो)"),
    "ga": (9, "Ga (గ / ग)"),
    "gi": (9, "Gi (గి / गि)"),
    # 11. Kumbha
    "gu": (10, "Gu (గు / गु)"),
    "ge": (10, "Ge (గె / गे)"),
    "go": (10, "Go (గొ / गो)"),
    "sa": (10, "Sa (స / स)"),
    "si": (10, "Si (సి / सि)"),
    "su": (10, "Su (సు / सु)"),
    "se": (10, "Se (సె / से)"),
    "so": (10, "So (సొ / सो)"),
    "da_hard": (10, "Da — Hard Retroflex (డ / ड)"),
    # 12. Meena
    "di_hard": (11, "Di — Hard Retroflex (డి / डि)"),
    "du_hard": (11, "Du — Hard Retroflex (డు / डु)"),
    "tha_soft": (11, "Tha / Gya (థ/జ్ఞ / थ/ज्ञ)"),
    "jha": (11, "Jha (ఝ / झ)"),
    "nya": (11, "Nya (ఞ / ञ)"),
    "de_hard": (11, "De — Hard Retroflex (డె / डे)"),
    "do_hard": (11, "Do — Hard Retroflex (డొ / डो)"),
    "cha": (11, "Cha (చ / च)"),
    "chi": (11, "Chi (చి / चि)"),
}

PRONUNCIATION_CHOICES = [
    {"key": k, "label": label, "rashi": RASHI_DB[r_idx]["sanskrit"], "english": RASHI_DB[r_idx]["english"]}
    for k, (r_idx, label) in SYLLABLE_TO_RASHI.items()
]

# Unicode script maps for Telugu (0x0C00) and Devanagari (0x0900)
_TELUGU_VOWELS = {
    "అ": "a", "ఆ": "a",
    "ఇ": "i", "ఈ": "i",
    "ఉ": "u", "ఊ": "u",
    "ఋ": "ri",
    "ఎ": "e", "ఏ": "e", "ఐ": "a",
    "ఒ": "o", "ఓ": "o", "ఔ": "a",
}
_TELUGU_CONSONANTS = {
    "క": "k", "ఖ": "kh", "గ": "g", "ఘ": "gh", "ఙ": "ng",
    "చ": "ch", "ఛ": "chh", "జ": "j", "ఝ": "jh", "ఞ": "ny",
    "ట": "t_hard", "ఠ": "th_hard", "డ": "d_hard", "ఢ": "dh_hard", "ణ": "n_hard",
    "త": "t_soft", "థ": "th_soft", "ద": "d_soft", "ధ": "dh", "న": "n_soft",
    "ప": "p", "ఫ": "ph", "బ": "b", "భ": "bh", "మ": "m",
    "య": "y", "ర": "r", "ల": "l", "వ": "v",
    "శ": "sh", "ష": "sh", "స": "s", "హ": "h",
}
_TELUGU_MATRAS = {
    "ా": "a", "ి": "i", "ీ": "i", "ు": "u", "ూ": "u",
    "ృ": "i", "ె": "e", "ే": "e", "ై": "e",
    "ొ": "o", "ో": "o", "ౌ": "o",
}

_HINDI_VOWELS = {
    "अ": "a", "आ": "a",
    "इ": "i", "ई": "i",
    "उ": "u", "ऊ": "u",
    "ऋ": "ri",
    "ए": "e", "ऐ": "e",
    "ओ": "o", "औ": "o",
}
_HINDI_CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ng",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "ny",
    "ट": "t_hard", "ठ": "th_hard", "ड": "d_hard", "ढ": "dh_hard", "ण": "n_hard",
    "त": "t_soft", "थ": "th_soft", "द": "d_soft", "ध": "dh", "न": "n_soft",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v",
    "श": "sh", "ष": "sh", "स": "s", "ह": "h",
}
_HINDI_MATRAS = {
    "ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u",
    "ृ": "i", "े": "e", "ै": "e",
    "ो": "o", "ौ": "o",
}


def _extract_first_name(raw_name: str, include_initials: bool = False) -> str:
    cleaned = " ".join(raw_name.strip().split())
    if not cleaned:
        return ""
    tokens = cleaned.split(" ")
    honorifics = {"mr", "mr.", "mrs", "mrs.", "ms", "ms.", "dr", "dr.", "sri", "shri", "smt", "smt."}
    while len(tokens) > 1 and tokens[0].lower() in honorifics:
        tokens.pop(0)
    if not include_initials:
        # Ignore leading single-letter initials like "K." or "S" when followed by a first name
        while len(tokens) > 1 and re.fullmatch(r"[A-Za-z]\.?", tokens[0]):
            tokens.pop(0)
    # Ignore trailing surnames/initials by returning the primary first name token
    return tokens[0].strip(".,;:-")


def _map_consonant_vowel_to_candidates(cons: str, vowel: str) -> list[str]:
    """Map a parsed phonetic (consonant_code, vowel_code) pair to canonical SYLLABLE_TO_RASHI keys."""
    if not cons:
        return [vowel] if vowel in SYLLABLE_TO_RASHI else ["a"]

    # Direct exact mappings
    direct = {
        ("ch", "a"): ["cha"], ("ch", "i"): ["chi"], ("ch", "u"): ["chu"], ("ch", "e"): ["che"], ("ch", "o"): ["cho"],
        ("chh", "a"): ["chha"], ("chh", "i"): ["chha"], ("chh", "u"): ["chha"], ("chh", "e"): ["chha"], ("chh", "o"): ["chha"],
        ("l", "a"): ["la"], ("l", "i"): ["li"], ("l", "u"): ["lu"], ("l", "e"): ["le"], ("l", "o"): ["lo"],
        ("v", "a"): ["va"], ("v", "i"): ["vi"], ("v", "u"): ["vu"], ("v", "e"): ["ve"], ("v", "o"): ["vo"],
        ("k", "a"): ["ka"], ("k", "i"): ["ki"], ("k", "u"): ["ku"], ("k", "e"): ["ke"], ("k", "o"): ["ko"],
        ("gh", "a"): ["gha"], ("gh", "i"): ["gha"], ("gh", "u"): ["gha"], ("gh", "e"): ["gha"], ("gh", "o"): ["gha"],
        ("ng", "a"): ["nga"], ("ng", "i"): ["nga"], ("ng", "u"): ["nga"], ("ng", "e"): ["nga"], ("ng", "o"): ["nga"],
        ("h", "a"): ["ha"], ("h", "i"): ["hi"], ("h", "u"): ["hu"], ("h", "e"): ["he"], ("h", "o"): ["ho"],
        ("m", "a"): ["ma"], ("m", "i"): ["mi"], ("m", "u"): ["mu"], ("m", "e"): ["me"], ("m", "o"): ["mo"],
        ("p", "a"): ["pa"], ("p", "i"): ["pi"], ("p", "u"): ["pu"], ("p", "e"): ["pe"], ("p", "o"): ["po"],
        ("sh", "a"): ["sha"], ("sh", "i"): ["sha"], ("sh", "u"): ["sha"], ("sh", "e"): ["sha"], ("sh", "o"): ["sha"],
        ("r", "a"): ["ra"], ("r", "i"): ["ri"], ("r", "u"): ["ru"], ("r", "e"): ["re"], ("r", "o"): ["ro"],
        ("y", "a"): ["ya"], ("y", "i"): ["yi"], ("y", "u"): ["yu"], ("y", "e"): ["ye"], ("y", "o"): ["yo"],
        ("bh", "a"): ["bha"], ("bh", "i"): ["bhi"], ("bh", "u"): ["bhu"], ("bh", "e"): ["bhe"], ("bh", "o"): ["bho"],
        ("b", "a"): ["bha", "pa"], ("b", "i"): ["bhi", "pi"], ("b", "u"): ["bhu", "pu"], ("b", "e"): ["bhe", "pe"], ("b", "o"): ["bho", "po"],
        ("ph", "a"): ["pha"], ("ph", "i"): ["pha"], ("ph", "u"): ["pha"], ("ph", "e"): ["pha"], ("ph", "o"): ["pha"],
        ("j", "a"): ["ja"], ("j", "i"): ["ji"], ("j", "u"): ["ju"], ("j", "e"): ["je"], ("j", "o"): ["jo"],
        ("kh", "a"): ["kha"], ("kh", "i"): ["ju"], ("kh", "u"): ["je"], ("kh", "e"): ["jo"], ("kh", "o"): ["kha"],
        ("g", "a"): ["ga"], ("g", "i"): ["gi"], ("g", "u"): ["gu"], ("g", "e"): ["ge"], ("g", "o"): ["go"],
        ("s", "a"): ["sa"], ("s", "i"): ["si"], ("s", "u"): ["su"], ("s", "e"): ["se"], ("s", "o"): ["so"],
        ("jh", "a"): ["jha"], ("jh", "i"): ["jha"], ("jh", "u"): ["jha"], ("jh", "e"): ["jha"], ("jh", "o"): ["jha"],
        ("ny", "a"): ["nya"], ("ny", "i"): ["nya"], ("ny", "u"): ["nya"], ("ny", "e"): ["nya"], ("ny", "o"): ["nya"],
        ("gy", "a"): ["tha_soft"],
        # Explicit dental vs retroflex from Unicode scripts
        ("d_soft", "a"): ["da_soft"], ("d_soft", "i"): ["di_soft"], ("d_soft", "u"): ["du_soft"], ("d_soft", "e"): ["de_soft"], ("d_soft", "o"): ["do_soft"],
        ("d_hard", "a"): ["da_hard"], ("d_hard", "i"): ["di_hard"], ("d_hard", "u"): ["du_hard"], ("d_hard", "e"): ["de_hard"], ("d_hard", "o"): ["do_hard"],
        ("t_soft", "a"): ["ta_soft"], ("t_soft", "i"): ["ti_soft"], ("t_soft", "u"): ["tu_soft"], ("t_soft", "e"): ["te_soft"], ("t_soft", "o"): ["to_soft"],
        ("t_hard", "a"): ["ta_hard"], ("t_hard", "i"): ["ti_hard"], ("t_hard", "u"): ["tu_hard"], ("t_hard", "e"): ["te_hard"], ("t_hard", "o"): ["to_hard"],
        ("th_soft", "a"): ["tha_soft"], ("th_soft", "i"): ["ti_soft"], ("th_soft", "u"): ["tu_soft"], ("th_soft", "e"): ["te_soft"], ("th_soft", "o"): ["to_soft"],
        ("th_hard", "a"): ["tha_hard"], ("th_hard", "i"): ["ti_hard"], ("th_hard", "u"): ["tu_hard"], ("th_hard", "e"): ["te_hard"], ("th_hard", "o"): ["to_hard"],
        ("dh", "a"): ["dha"], ("dh", "i"): ["di_soft"], ("dh", "u"): ["du_soft"], ("dh", "e"): ["de_soft"], ("dh", "o"): ["do_soft"],
        ("dh_hard", "a"): ["dha_hard"], ("dh_hard", "i"): ["di_hard"], ("dh_hard", "u"): ["du_hard"], ("dh_hard", "e"): ["de_hard"], ("dh_hard", "o"): ["do_hard"],
        ("n_soft", "a"): ["na_soft"], ("n_soft", "i"): ["ni"], ("n_soft", "u"): ["nu"], ("n_soft", "e"): ["ne"], ("n_soft", "o"): ["no"],
        ("n_hard", "a"): ["na_hard"], ("n_hard", "i"): ["ni"], ("n_hard", "u"): ["nu"], ("n_hard", "e"): ["ne"], ("n_hard", "o"): ["no"],
        # English ambiguous D, T, Th, N, Dh, C
        ("d", "a"): ["da_soft", "da_hard"], ("d", "i"): ["di_soft", "di_hard"], ("d", "u"): ["du_soft", "du_hard"], ("d", "e"): ["de_soft", "de_hard"], ("d", "o"): ["do_soft", "do_hard"],
        ("t", "a"): ["ta_soft", "ta_hard"], ("t", "i"): ["ti_soft", "ti_hard"], ("t", "u"): ["tu_soft", "tu_hard"], ("t", "e"): ["te_soft", "te_hard"], ("t", "o"): ["to_soft", "to_hard"],
        ("th", "a"): ["tha_hard", "tha_soft"], ("th", "i"): ["ti_soft", "ti_hard"], ("th", "u"): ["tu_soft", "tu_hard"], ("th", "e"): ["te_soft", "te_hard"], ("th", "o"): ["to_soft", "to_hard"],
        ("n", "a"): ["na_soft", "na_hard"], ("n", "i"): ["ni"], ("n", "u"): ["nu"], ("n", "e"): ["ne"], ("n", "o"): ["no"],
        ("c", "a"): ["ka", "cha"], ("c", "i"): ["si", "chi"], ("c", "u"): ["ku", "chu"], ("c", "e"): ["se", "che"], ("c", "o"): ["ko", "cho"],
    }
    return direct.get((cons, vowel), [f"{cons}{vowel}"] if f"{cons}{vowel}" in SYLLABLE_TO_RASHI else ["a"])


def _detect_unicode_syllable(word: str, vowels: dict, consonants: dict, matras: dict) -> list[str] | None:
    if not word:
        return None
    ch0 = word[0]
    if ch0 in vowels:
        return [vowels[ch0]]
    if ch0 in consonants:
        cons = consonants[ch0]
        # Handle Devanagari/Telugu conjunct "జ్ఞ" / "ज्ञ"
        if len(word) >= 3 and ch0 in {"జ", "ज"} and word[1] in {"్", "्"} and word[2] in {"ఞ", "ञ"}:
            return ["tha_soft"]
        if len(word) >= 2 and word[1] in matras:
            vowel = matras[word[1]]
            # Special ri matra for Ka/Pa/etc.
            if word[1] in {"ృ", "ृ"} and cons == "k":
                return ["ki"]
            return _map_consonant_vowel_to_candidates(cons, vowel)
        return _map_consonant_vowel_to_candidates(cons, "a")
    return None


def _detect_english_syllable(word: str) -> list[str]:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return ["a"]

    # Check leading vowel
    if w[0] in {"a", "e", "i", "o", "u"}:
        if w.startswith(("ee", "ea", "i")):
            return ["i"]
        if w.startswith(("oo", "u")):
            return ["u"]
        if w.startswith(("ae", "e")):
            return ["e"]
        if w.startswith(("au", "ow", "o")):
            return ["o"]
        return ["a"]

    # Match consonant prefix (longest first)
    clusters = [
        ("chh", "chh"), ("ch", "ch"), ("sh", "sh"), ("bh", "bh"),
        ("ph", "ph"), ("f", "ph"), ("gh", "gh"), ("kh", "kh"),
        ("jh", "jh"), ("th", "th"), ("dh", "dh"), ("ng", "ng"),
        ("ny", "ny"), ("gy", "gy"), ("w", "v"), ("v", "v"),
        ("k", "k"), ("q", "k"), ("g", "g"), ("j", "j"), ("z", "j"),
        ("t", "t"), ("d", "d"), ("n", "n"), ("p", "p"), ("b", "b"),
        ("m", "m"), ("y", "y"), ("r", "r"), ("l", "l"), ("s", "s"),
        ("h", "h"), ("c", "c"),
    ]
    cons = ""
    rest = w
    for prefix, code in clusters:
        if w.startswith(prefix):
            cons = code
            rest = w[len(prefix):]
            break

    # Match vowel nucleus
    vowel = "a"
    if rest.startswith(("ee", "ea", "ie", "i", "y")):
        vowel = "i"
    elif rest.startswith(("oo", "ou", "u")):
        vowel = "u"
    elif rest.startswith(("ae", "ei", "e")):
        vowel = "e"
    elif rest.startswith(("o", "au", "aw")):
        vowel = "o"
    elif rest.startswith(("ai", "a")):
        vowel = "a"

    return _map_consonant_vowel_to_candidates(cons, vowel)


def calculate_nama_rashi(
    first_name: str,
    language: str = "English",
    manual_syllable: str | None = None,
    include_initials: bool = False,
) -> dict:
    """Method A: Calculate Nama Rashi from First Name ONLY. Never calculates Nama Nakshatra."""
    extracted = _extract_first_name(first_name, include_initials=include_initials)
    if not extracted:
        raise ValueError("Enter a valid First Name to calculate Nama Rashi.")

    if manual_syllable:
        key = manual_syllable.strip().lower()
        if key not in SYLLABLE_TO_RASHI:
            raise ValueError(f"Unsupported starting pronunciation '{manual_syllable}'.")
        candidates = [key]
        manual_used = True
    else:
        manual_used = False
        if any("\u0C00" <= ch <= "\u0C7F" for ch in extracted):
            candidates = _detect_unicode_syllable(extracted, _TELUGU_VOWELS, _TELUGU_CONSONANTS, _TELUGU_MATRAS) or ["a"]
        elif any("\u0900" <= ch <= "\u097F" for ch in extracted):
            candidates = _detect_unicode_syllable(extracted, _HINDI_VOWELS, _HINDI_CONSONANTS, _HINDI_MATRAS) or ["a"]
        else:
            candidates = _detect_english_syllable(extracted)

    primary_key = candidates[0]
    rashi_idx, syllable_label = SYLLABLE_TO_RASHI[primary_key]
    rashi = RASHI_DB[rashi_idx]

    options = []
    seen = set()
    for c_key in candidates:
        if c_key in SYLLABLE_TO_RASHI and c_key not in seen:
            seen.add(c_key)
            c_idx, c_label = SYLLABLE_TO_RASHI[c_key]
            c_rashi = RASHI_DB[c_idx]
            options.append(
                {
                    "syllable_key": c_key,
                    "syllable_label": c_label,
                    "nama_rashi": c_rashi["sanskrit"],
                    "english_sign": c_rashi["english"],
                    "lord": c_rashi["lord"],
                }
            )

    return {
        "calculation_type": "nama_rashi",
        "first_name": extracted,
        "input_name": first_name.strip(),
        "language": language,
        "starting_syllable_key": primary_key,
        "starting_syllable": syllable_label,
        "nama_rashi": rashi["sanskrit"],
        "nama_rashi_telugu": rashi["telugu"],
        "nama_rashi_hindi": rashi["hindi"],
        "english_sign": rashi["english"],
        "symbol": rashi["symbol"],
        "nama_rashi_lord": rashi["lord"],
        "element": rashi["element"],
        "is_ambiguous": len(options) > 1 and not manual_used,
        "manual_confirmation_used": manual_used,
        "pronunciation_options": options,
        "all_pronunciation_choices": PRONUNCIATION_CHOICES,
        "method": "Traditional Vedic Akshara / Starting Syllable Mapping (Nama Rashi only)",
    }


# ---------------------------------------------------------------------------
# 4. METHOD B – SWISS EPHEMERIS JANMA NAKSHATRA & JANMA RASHI
# ---------------------------------------------------------------------------

def local_to_utc_validated(birth_date: date, birth_time: time, tz_name: str, dst_fold: int = 0) -> dict:
    """Convert local birth date & time to UTC with strict DST & historical timezone validation."""
    try:
        zone = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        raise ValueError(f"Unknown IANA timezone '{tz_name}'.")

    dt0 = datetime.combine(birth_date, birth_time, tzinfo=zone)
    dt1 = dt0.replace(fold=1)

    utc0 = dt0.astimezone(timezone.utc)
    back0 = utc0.astimezone(zone)
    if (back0.year, back0.month, back0.day, back0.hour, back0.minute, back0.second) != (
        birth_date.year, birth_date.month, birth_date.day, birth_time.hour, birth_time.minute, birth_time.second
    ):
        raise ValueError(
            f"The local time {birth_time.strftime('%H:%M')} on {birth_date.isoformat()} does not exist in {tz_name} due to a Daylight Saving Time forward jump."
        )

    is_ambiguous = dt0.utcoffset() != dt1.utcoffset()
    chosen_local = dt1 if (is_ambiguous and dst_fold == 1) else dt0
    chosen_utc = chosen_local.astimezone(timezone.utc)

    offset = chosen_local.utcoffset()
    total_seconds = int(offset.total_seconds()) if offset is not None else 0
    sign = "+" if total_seconds >= 0 else "-"
    abs_sec = abs(total_seconds)
    hours, rem = divmod(abs_sec, 3600)
    minutes = rem // 60
    offset_str = f"{sign}{hours:02d}:{minutes:02d}"
    abbr = chosen_local.tzname() or tz_name
    dst = chosen_local.dst()

    return {
        "local_datetime": chosen_local.isoformat(),
        "utc_datetime": chosen_utc,
        "utc_iso": chosen_utc.replace(microsecond=0).isoformat(),
        "timezone": tz_name,
        "utc_offset": offset_str,
        "utc_offset_label": f"UTC{offset_str} ({abbr})",
        "dst_active": bool(dst and dst.total_seconds() != 0),
        "dst_ambiguous": is_ambiguous,
    }


def nakshatra_rashi_from_sidereal_lon(sidereal_lon: float) -> dict:
    """Compute exact Janma Rashi, Janma Nakshatra, and Pada from a sidereal Moon longitude (0..360)."""
    lon = sidereal_lon % 360.0
    rashi_idx = int(lon // 30.0) % 12
    rashi = RASHI_DB[rashi_idx]

    nak_idx = int(lon // NAK_SPAN) % 27
    nak = NAKSHATRA_DB[nak_idx]

    within_nak = lon - (nak_idx * NAK_SPAN)
    pada_num = min(4, int(within_nak // PADA_SPAN) + 1)
    pada_info = nak["padas"][pada_num - 1]

    deg_in_sign = lon % 30.0
    d = int(deg_in_sign)
    m_float = (deg_in_sign - d) * 60.0
    m = int(m_float)
    s = int(round((m_float - m) * 60.0))
    if s == 60:
        s = 0
        m += 1
    if m == 60:
        m = 0
        d += 1

    return {
        "sidereal_moon_longitude": round(lon, 6),
        "sidereal_degree_label": f"{d}° {m:02d}' {s:02d}\" {rashi['sanskrit']}",
        "janma_rashi": rashi["sanskrit"],
        "janma_rashi_english": rashi["english"],
        "janma_rashi_telugu": rashi["telugu"],
        "janma_rashi_hindi": rashi["hindi"],
        "janma_rashi_symbol": rashi["symbol"],
        "janma_rashi_lord": rashi["lord"],
        "janma_rashi_number": rashi["number"],
        "janma_nakshatra": nak["name"],
        "janma_nakshatra_number": nak["number"],
        "janma_nakshatra_lord": nak["lord"],
        "nakshatra_pada": pada_num,
        "pada_syllable": pada_info["syllable"],
        "spans_two_rashis": nak["spans_two_rashis"],
    }


def calculate_lunar_astronomy_swisseph(utc_dt: datetime) -> dict:
    """Execute Swiss Ephemeris calculation (Julian Day -> Tropical Moon -> Lahiri Ayanamsa -> Sidereal Moon)."""
    if utc_dt.tzinfo is None:
        raise ValueError("UTC datetime must be timezone-aware.")
    utc_dt = utc_dt.astimezone(timezone.utc)

    hour_decimal = utc_dt.hour + (utc_dt.minute / 60.0) + (utc_dt.second / 3600.0)
    jd_ut = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, hour_decimal, swe.GREG_CAL)

    swe.set_sid_mode(swe.SIDM_LAHIRI)
    moon_data, _ret_flag = swe.calc_ut(jd_ut, swe.MOON, swe.FLG_MOSEPH | swe.FLG_SPEED)
    tropical_moon_lon = float(moon_data[0]) % 360.0
    moon_speed = float(moon_data[3])

    lahiri_ayanamsa = float(swe.get_ayanamsa_ut(jd_ut))
    sidereal_moon_lon = (tropical_moon_lon - lahiri_ayanamsa + 360.0) % 360.0

    derived = nakshatra_rashi_from_sidereal_lon(sidereal_moon_lon)
    return {
        **derived,
        "tropical_moon_longitude": round(tropical_moon_lon, 6),
        "lahiri_ayanamsa": round(lahiri_ayanamsa, 6),
        "julian_day": round(jd_ut, 6),
        "moon_speed_deg_per_day": round(moon_speed, 4),
        "ephemeris_method": "Swiss Ephemeris (pyswisseph Moshier, SIDM_LAHIRI)",
    }


def resolve_birth_location(
    city: str,
    state: str = "",
    country: str = "",
    latitude: float | None = None,
    longitude: float | None = None,
    tz_name: str | None = None,
    birth_date: date | None = None,
    birth_time: time | None = None,
) -> dict:
    if latitude is not None and longitude is not None:
        if not -90.0 <= latitude <= 90.0 or not -180.0 <= longitude <= 180.0:
            raise ValueError("Latitude must be between -90 and 90, and longitude between -180 and 180.")
        resolved_tz = tz_name or timezone_for_coords(latitude, longitude)
        if not resolved_tz:
            raise ValueError("Could not determine timezone from coordinates.")
        tz_info = historical_timezone_info(resolved_tz, birth_date, birth_time)
        if not tz_info["valid"]:
            raise ValueError(f"Invalid timezone '{resolved_tz}'.")
        return {
            "city": city,
            "state": state,
            "country": country,
            "display_name": ", ".join(p for p in [city, state, country] if p) or "Selected coordinates",
            "latitude": round(latitude, 6),
            "longitude": round(longitude, 6),
            "timezone": resolved_tz,
            "utc_offset_label": tz_info["utc_offset_label"],
        }

    geo = geocode_structured_place(
        country=country,
        state=state,
        city=city,
        birth_date=birth_date,
        birth_time=birth_time,
    )
    if not geo.get("resolved"):
        raise ValueError(geo.get("error") or "Birth location could not be geocoded.")
    return {
        "city": geo.get("city") or city,
        "state": geo.get("state") or state,
        "country": geo.get("country") or country,
        "display_name": geo["display_name"],
        "latitude": geo["latitude"],
        "longitude": geo["longitude"],
        "timezone": geo["timezone"],
        "utc_offset_label": geo["utc_offset_label"],
    }


def calculate_birth_rashi_nakshatra(
    full_name: str,
    birth_date: date,
    birth_time: time,
    city: str,
    state: str = "",
    country: str = "",
    latitude: float | None = None,
    longitude: float | None = None,
    tz_name: str | None = None,
    dst_fold: int = 0,
) -> dict:
    """Method B: Calculate Janma Nakshatra, Pada & Janma Rashi using Swiss Ephemeris."""
    loc = resolve_birth_location(
        city=city,
        state=state,
        country=country,
        latitude=latitude,
        longitude=longitude,
        tz_name=tz_name,
        birth_date=birth_date,
        birth_time=birth_time,
    )
    time_conv = local_to_utc_validated(birth_date, birth_time, loc["timezone"], dst_fold=dst_fold)
    astro = calculate_lunar_astronomy_swisseph(time_conv["utc_datetime"])

    return {
        "calculation_type": "birth_details",
        "personal": {
            "full_name": full_name.strip(),
            "birth_date": birth_date.isoformat(),
            "birth_time": birth_time.strftime("%H:%M:%S" if birth_time.second else "%H:%M"),
            "birth_city": loc["city"],
            "state": loc["state"],
            "country": loc["country"],
            "location_display": loc["display_name"],
            "latitude": loc["latitude"],
            "longitude": loc["longitude"],
            "timezone": loc["timezone"],
            "utc_offset": time_conv["utc_offset"],
            "utc_offset_label": time_conv["utc_offset_label"],
            "dst_active": time_conv["dst_active"],
            "dst_ambiguous": time_conv["dst_ambiguous"],
        },
        "birth_result": {
            "janma_nakshatra": astro["janma_nakshatra"],
            "janma_nakshatra_number": astro["janma_nakshatra_number"],
            "janma_nakshatra_lord": astro["janma_nakshatra_lord"],
            "nakshatra_pada": astro["nakshatra_pada"],
            "pada_syllable": astro["pada_syllable"],
            "janma_rashi": astro["janma_rashi"],
            "janma_rashi_english": astro["janma_rashi_english"],
            "janma_rashi_telugu": astro["janma_rashi_telugu"],
            "janma_rashi_hindi": astro["janma_rashi_hindi"],
            "janma_rashi_symbol": astro["janma_rashi_symbol"],
            "janma_rashi_lord": astro["janma_rashi_lord"],
        },
        "astronomical": {
            "tropical_moon_longitude": astro["tropical_moon_longitude"],
            "sidereal_moon_longitude": astro["sidereal_moon_longitude"],
            "sidereal_degree_label": astro["sidereal_degree_label"],
            "lahiri_ayanamsa": astro["lahiri_ayanamsa"],
            "julian_day": astro["julian_day"],
            "utc_birth_time": time_conv["utc_iso"],
            "ephemeris_method": astro["ephemeris_method"],
        },
    }


def calculate_combined_rashi_nakshatra(
    full_name: str,
    birth_date: date,
    birth_time: time,
    city: str,
    state: str = "",
    country: str = "",
    language: str = "English",
    manual_syllable: str | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
    tz_name: str | None = None,
    dst_fold: int = 0,
) -> dict:
    """Method C: Independently compute Nama Rashi + Janma Nakshatra + Janma Rashi & compare."""
    nama = calculate_nama_rashi(
        first_name=full_name,
        language=language,
        manual_syllable=manual_syllable,
    )
    birth = calculate_birth_rashi_nakshatra(
        full_name=full_name,
        birth_date=birth_date,
        birth_time=birth_time,
        city=city,
        state=state,
        country=country,
        latitude=latitude,
        longitude=longitude,
        tz_name=tz_name,
        dst_fold=dst_fold,
    )

    same_rashi = nama["nama_rashi"] == birth["birth_result"]["janma_rashi"]
    comparison_note = (
        f"Your Nama Rashi ({nama['nama_rashi']} / {nama['english_sign']}) matches your astronomical Janma Rashi ({birth['birth_result']['janma_rashi']})."
        if same_rashi
        else (
            f"Your Nama Rashi ({nama['nama_rashi']} – {nama['english_sign']}) differs from your Janma Rashi "
            f"({birth['birth_result']['janma_rashi']} – {birth['birth_result']['janma_rashi_english']}). "
            "Both are valid and preserved independently: Nama Rashi is based on the traditional starting syllable of your name, "
            "whereas Janma Rashi is based on the Moon's exact sidereal position at birth."
        )
    )

    return {
        "calculation_type": "combined",
        "personal": birth["personal"],
        "nama_rashi_result": nama,
        "birth_result": birth["birth_result"],
        "astronomical": birth["astronomical"],
        "comparison": {
            "matches": same_rashi,
            "nama_rashi": nama["nama_rashi"],
            "janma_rashi": birth["birth_result"]["janma_rashi"],
            "explanation": comparison_note,
        },
    }
