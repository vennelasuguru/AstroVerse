"""Traditional Ashtakoota (36-Guna) Vedic compatibility from sidereal Moon Rashi and Nakshatra."""

from app.astronomy import NAKSHATRAS, VEDIC_SIGNS

# Rashi indices: 0=Aries .. 11=Pisces
RASHI_LORDS = [
    "Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
    "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter",
]

# Varna rank per Rashi: 3=Brahmin (Water), 2=Kshatriya (Fire), 1=Vaishya (Earth), 0=Shudra (Air)
RASHI_VARNA = [2, 1, 0, 3, 2, 1, 0, 3, 2, 1, 0, 3]

# Vashya group per Rashi: 0=Chatushpada, 1=Manava, 2=Jalachara, 3=Vanachara, 4=Keeta
RASHI_VASHYA = [0, 0, 1, 2, 3, 1, 1, 4, 0, 2, 1, 2]

# 27 Nakshatra Yoni animal & gender (0..26)
NAK_YONI = [
    ("Horse", "M"), ("Elephant", "M"), ("Sheep", "F"), ("Serpent", "M"), ("Serpent", "F"),
    ("Dog", "F"), ("Cat", "F"), ("Sheep", "M"), ("Cat", "M"), ("Rat", "M"),
    ("Rat", "F"), ("Cow", "M"), ("Buffalo", "F"), ("Tiger", "F"), ("Buffalo", "M"),
    ("Tiger", "M"), ("Deer", "F"), ("Deer", "M"), ("Dog", "M"), ("Monkey", "M"),
    ("Mongoose", "M"), ("Monkey", "F"), ("Lion", "F"), ("Horse", "F"), ("Lion", "M"),
    ("Cow", "F"), ("Elephant", "F"),
]

YONI_ENEMIES = {
    frozenset({"Cow", "Tiger"}),
    frozenset({"Elephant", "Lion"}),
    frozenset({"Horse", "Buffalo"}),
    frozenset({"Dog", "Deer"}),
    frozenset({"Serpent", "Mongoose"}),
    frozenset({"Monkey", "Sheep"}),
    frozenset({"Cat", "Rat"}),
}

# 27 Nakshatra Gana: 0=Deva, 1=Manushya, 2=Rakshasa
NAK_GANA = [
    0, 1, 2, 1, 0, 1, 0, 0, 2,
    2, 1, 1, 0, 2, 0, 2, 0, 2,
    2, 1, 1, 0, 2, 2, 1, 1, 0,
]

# 27 Nakshatra Nadi: 0=Adi, 1=Madhya, 2=Antya
NAK_NADI = [
    0, 1, 2, 2, 1, 0, 0, 1, 2,
    0, 1, 2, 2, 1, 0, 0, 1, 2,
    0, 1, 2, 2, 1, 0, 0, 1, 2,
]

FRIENDSHIP = {
    "Sun": {"friends": {"Moon", "Mars", "Jupiter"}, "neutral": {"Mercury"}, "enemies": {"Venus", "Saturn"}},
    "Moon": {"friends": {"Sun", "Mercury"}, "neutral": {"Mars", "Jupiter", "Venus", "Saturn"}, "enemies": set()},
    "Mars": {"friends": {"Sun", "Moon", "Jupiter"}, "neutral": {"Venus", "Saturn"}, "enemies": {"Mercury"}},
    "Mercury": {"friends": {"Sun", "Venus"}, "neutral": {"Mars", "Jupiter", "Saturn"}, "enemies": {"Moon"}},
    "Jupiter": {"friends": {"Sun", "Moon", "Mars"}, "neutral": {"Saturn"}, "enemies": {"Mercury", "Venus"}},
    "Venus": {"friends": {"Mercury", "Saturn"}, "neutral": {"Mars", "Jupiter"}, "enemies": {"Sun", "Moon"}},
    "Saturn": {"friends": {"Mercury", "Venus"}, "neutral": {"Jupiter"}, "enemies": {"Sun", "Moon", "Mars"}},
}

GANA_NAMES = ["Deva", "Manushya", "Rakshasa"]
NADI_NAMES = ["Adi (Vata)", "Madhya (Pitta)", "Antya (Kapha)"]


def _nak_index(sidereal_lon: float) -> int:
    return int((sidereal_lon % 360.0) // (360.0 / 27.0)) % 27


def _planet_rel(a: str, b: str) -> str:
    if b in FRIENDSHIP[a]["friends"]:
        return "friend"
    if b in FRIENDSHIP[a]["neutral"]:
        return "neutral"
    return "enemy"


def ashtakoota_match(moon_lon_a: float, moon_lon_b: float) -> dict:
    rashi_a = int((moon_lon_a % 360.0) // 30.0) % 12
    rashi_b = int((moon_lon_b % 360.0) // 30.0) % 12
    nak_a = _nak_index(moon_lon_a)
    nak_b = _nak_index(moon_lon_b)

    # 1. Varna (max 1)
    varna = 1.0 if RASHI_VARNA[rashi_a] >= RASHI_VARNA[rashi_b] else 0.0

    # 2. Vashya (max 2)
    va, vb = RASHI_VASHYA[rashi_a], RASHI_VASHYA[rashi_b]
    if rashi_a == rashi_b or va == vb:
        vashya = 2.0
    elif frozenset({va, vb}) in {frozenset({0, 1}), frozenset({1, 2})}:
        vashya = 1.0
    else:
        vashya = 0.5

    # 3. Tara (max 3)
    tara_ab = ((nak_b - nak_a) % 27) % 9 + 1
    tara_ba = ((nak_a - nak_b) % 27) % 9 + 1
    bad_tara = {3, 5, 7}
    if tara_ab not in bad_tara and tara_ba not in bad_tara:
        tara = 3.0
    elif tara_ab not in bad_tara or tara_ba not in bad_tara:
        tara = 1.5
    else:
        tara = 0.0

    # 4. Yoni (max 4)
    ani_a, _ = NAK_YONI[nak_a]
    ani_b, _ = NAK_YONI[nak_b]
    if ani_a == ani_b:
        yoni = 4.0
    elif frozenset({ani_a, ani_b}) in YONI_ENEMIES:
        yoni = 0.0
    else:
        yoni = 2.0

    # 5. Graha Maitri (max 5)
    lord_a, lord_b = RASHI_LORDS[rashi_a], RASHI_LORDS[rashi_b]
    if lord_a == lord_b:
        maitri = 5.0
    else:
        ra, rb = _planet_rel(lord_a, lord_b), _planet_rel(lord_b, lord_a)
        if ra == "friend" and rb == "friend":
            maitri = 5.0
        elif "friend" in {ra, rb} and "neutral" in {ra, rb}:
            maitri = 4.0
        elif ra == "neutral" and rb == "neutral":
            maitri = 3.0
        elif ("friend" in {ra, rb} and "enemy" in {ra, rb}):
            maitri = 1.0
        elif ("neutral" in {ra, rb} and "enemy" in {ra, rb}):
            maitri = 0.5
        else:
            maitri = 0.0

    # 6. Gana (max 6)
    ga, gb = NAK_GANA[nak_a], NAK_GANA[nak_b]
    if ga == gb:
        gana = 6.0
    elif {ga, gb} == {0, 1}:
        gana = 5.5
    elif {ga, gb} == {0, 2}:
        gana = 1.0
    else:
        gana = 0.0

    # 7. Bhakoot (max 7)
    diff = ((rashi_b - rashi_a) % 12) + 1
    bhakoot_inauspicious = {2, 5, 6, 8, 9, 12}
    bhakoot = 0.0 if diff in bhakoot_inauspicious else 7.0

    # 8. Nadi (max 8)
    na, nb = NAK_NADI[nak_a], NAK_NADI[nak_b]
    nadi = 8.0 if na != nb else 0.0

    total = round(varna + vashya + tara + yoni + maitri + gana + bhakoot + nadi, 1)
    kootas = [
        {"name": "Varna", "score": varna, "max": 1, "note": "Temperament & work approach"},
        {"name": "Vashya", "score": vashya, "max": 2, "note": "Mutual influence & adaptability"},
        {"name": "Tara", "score": tara, "max": 3, "note": "Nakshatra rhythm & well-being"},
        {"name": "Yoni", "score": yoni, "max": 4, "note": f"Instinctive compatibility ({ani_a} / {ani_b})"},
        {"name": "Graha Maitri", "score": maitri, "max": 5, "note": f"Rashi lords ({lord_a} & {lord_b})"},
        {"name": "Gana", "score": gana, "max": 6, "note": f"Nature ({GANA_NAMES[ga]} / {GANA_NAMES[gb]})"},
        {"name": "Bhakoot", "score": bhakoot, "max": 7, "note": f"Rashi distance ({diff}/12)"},
        {"name": "Nadi", "score": nadi, "max": 8, "note": f"Vitality ({NADI_NAMES[na]} / {NADI_NAMES[nb]})"},
    ]

    if total >= 25:
        band = "Strong traditional alignment (25+ / 36)"
    elif total >= 18:
        band = "Moderate traditional alignment (18–24.5 / 36)"
    else:
        band = "Lower traditional score (<18 / 36) — discuss nuances in consultation"

    return {
        "total_score": total,
        "max_score": 36,
        "summary_band": band,
        "person_a_rashi": VEDIC_SIGNS[rashi_a],
        "person_a_nakshatra": NAKSHATRAS[nak_a][0],
        "person_b_rashi": VEDIC_SIGNS[rashi_b],
        "person_b_nakshatra": NAKSHATRAS[nak_b][0],
        "kootas": kootas,
        "disclaimer": (
            "Ashtakoota Guna Milan is a traditional Vedic Nakshatra framework calculated from JPL DE421 "
            "sidereal Moon positions. It is cultural guidance, not a scientifically verified predictor of marriage success."
        ),
    }
