"""Independent Astrological Prediction Engines:
1. Personal Horoscope (individual birth chart + current transits + Dasha)
2. 2027 Individual Future Predictions (individual birth chart + Lahiri + 2027 transits + Mahadasha/Antardasha + Drishti)
3. 2027 General Rashi Predictions (all 12 Rashis based solely on Rashi Gochara & 2027 transits)

These two systems (Individual vs. General Rashi) are strictly separated.
"""

from datetime import date, datetime, time, timedelta, timezone
import math
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.astronomy import (
    NAKSHATRAS,
    RASHI_LORDS,
    RASHI_SHORT,
    RASHI_SLUGS,
    VEDIC_SIGNS,
    compute_2027_transits,
    dasha_on_date,
    sidereal_snapshot_at,
    sky_snapshot,
)

RASHI_META = [
    {"number": 1, "slug": "mesha", "sanskrit": "Mesha", "english": "Aries", "label": "Mesha (Aries)", "symbol": "♈", "element": "Fire", "ruler": "Mars"},
    {"number": 2, "slug": "vrishabha", "sanskrit": "Vrishabha", "english": "Taurus", "label": "Vrishabha (Taurus)", "symbol": "♉", "element": "Earth", "ruler": "Venus"},
    {"number": 3, "slug": "mithuna", "sanskrit": "Mithuna", "english": "Gemini", "label": "Mithuna (Gemini)", "symbol": "♊", "element": "Air", "ruler": "Mercury"},
    {"number": 4, "slug": "karka", "sanskrit": "Karka", "english": "Cancer", "label": "Karka (Cancer)", "symbol": "♋", "element": "Water", "ruler": "Moon"},
    {"number": 5, "slug": "simha", "sanskrit": "Simha", "english": "Leo", "label": "Simha (Leo)", "symbol": "♌", "element": "Fire", "ruler": "Sun"},
    {"number": 6, "slug": "kanya", "sanskrit": "Kanya", "english": "Virgo", "label": "Kanya (Virgo)", "symbol": "♍", "element": "Earth", "ruler": "Mercury"},
    {"number": 7, "slug": "tula", "sanskrit": "Tula", "english": "Libra", "label": "Tula (Libra)", "symbol": "♎", "element": "Air", "ruler": "Venus"},
    {"number": 8, "slug": "vrischika", "sanskrit": "Vrischika", "english": "Scorpio", "label": "Vrischika (Scorpio)", "symbol": "♏", "element": "Water", "ruler": "Mars"},
    {"number": 9, "slug": "dhanu", "sanskrit": "Dhanu", "english": "Sagittarius", "label": "Dhanu (Sagittarius)", "symbol": "♐", "element": "Fire", "ruler": "Jupiter"},
    {"number": 10, "slug": "makara", "sanskrit": "Makara", "english": "Capricorn", "label": "Makara (Capricorn)", "symbol": "♑", "element": "Earth", "ruler": "Saturn"},
    {"number": 11, "slug": "kumbha", "sanskrit": "Kumbha", "english": "Aquarius", "label": "Kumbha (Aquarius)", "symbol": "♒", "element": "Air", "ruler": "Saturn"},
    {"number": 12, "slug": "meena", "sanskrit": "Meena", "english": "Pisces", "label": "Meena (Pisces)", "symbol": "♓", "element": "Water", "ruler": "Jupiter"},
]

PLANET_THEMES = {
    "Sun": "vitality, leadership, authority, fatherly support, and core confidence",
    "Moon": "emotional clarity, mind, intuition, domestic peace, and adaptability",
    "Mars": "courage, initiative, decisive action, property, and physical stamina",
    "Mercury": "intellect, communication, commerce, analytical skill, and documentation",
    "Jupiter": "wisdom, expansion, fortune, mentorship, higher learning, and dharma",
    "Venus": "harmony, romance, marriage, artistic refinement, comforts, and wealth",
    "Saturn": "discipline, perseverance, structured career growth, accountability, and longevity",
    "Rahu": "ambition, unconventional breakthroughs, foreign or digital reach, and rapid change",
    "Ketu": "spiritual insight, detachment, research depth, and karmic resolution",
}

HOUSE_MEANINGS = {
    1: "self-identity, vitality, and personal direction",
    2: "accumulated wealth, speech, and family values",
    3: "courage, communication, siblings, and short journeys",
    4: "home, mother, emotional roots, property, and foundational education",
    5: "romance, creativity, children, speculative judgment, and higher intellect",
    6: "daily work, service, health habits, and overcoming competition",
    7: "marriage, committed partnerships, client dealings, and business alliances",
    8: "transformation, shared resources, research, and sudden shifts",
    9: "fortune, dharma, long journeys, mentors, and advanced study",
    10: "career status, profession, public recognition, and authority",
    11: "gains, income networks, friendships, and long-term aspirations",
    12: "reflection, retreat, foreign connections, and expenditure",
}

GOCHARA_GUIDANCE = {
    "Jupiter": {
        "favorable": {2, 5, 7, 9, 11},
        "good": "expands opportunities, mentorship, and auspicious outcomes",
        "mixed": "encourages inner recalibration, patience, and steady ethical effort",
    },
    "Saturn": {
        "favorable": {3, 6, 11},
        "good": "rewards disciplined effort, long-term commitments, and durable achievements",
        "mixed": "tests patience and asks for structured planning, realistic pacing, and responsibility",
    },
    "Rahu": {
        "favorable": {3, 6, 10, 11},
        "good": "opens ambitious breakthroughs, unconventional networks, and bold expansion",
        "mixed": "calls for clarity over impulse and careful verification before major commitments",
    },
    "Ketu": {
        "favorable": {3, 6, 11},
        "good": "sharpens intuition, detachment from distractions, and focused mastery",
        "mixed": "prompts inward reflection and releasing outdated expectations",
    },
}

HOUSE_ACTIONS = {
    1: "Choose one personal priority and give it a realistic weekly measure.",
    2: "Review spending and commitments before making promises or purchases.",
    3: "Follow up in writing and leave extra time for travel, messages, and coordination.",
    4: "Set a clear boundary between home duties and work, and finish one domestic task.",
    5: "Make room for study or creative practice while keeping speculative risks limited.",
    6: "Simplify a routine, clear one recurring task, and keep ordinary health habits steady.",
    7: "Confirm expectations directly and put important agreements in clear language.",
    8: "Keep a buffer for shared costs or delays, and verify details before a commitment.",
    9: "Check advice against reliable sources and make a practical plan for learning or travel.",
    10: "Set a visible work milestone and ask for specific feedback on the result.",
    11: "Follow up with useful contacts and turn one long-range aim into a near-term step.",
    12: "Protect recovery time and track expenses that are easy to overlook.",
}

PLANET_VERBS = {
    "Sun": "spotlights", "Moon": "draws mind and attention toward", "Mars": "raises the pace around", "Mercury": "brings decisions and conversations to",
    "Venus": "draws attention and cooperation toward", "Jupiter": "can widen options connected with",
    "Saturn": "asks for patient work on", "Rahu": "can amplify ambition around", "Ketu": "can prompt a quieter review of",
}


def _planet_month_clause(planet: str, position: dict, house: int) -> str:
    effect = PLANET_VERBS[planet]
    if planet == "Jupiter":
        effect = "supports growth in" if house in GOCHARA_GUIDANCE[planet]["favorable"] else "calls for measured judgment about"
    elif planet == "Saturn":
        effect = "rewards disciplined effort in" if house in GOCHARA_GUIDANCE[planet]["favorable"] else "requires patience with"
    elif planet == "Rahu":
        effect = "can open unconventional routes through" if house in GOCHARA_GUIDANCE[planet]["favorable"] else "calls for verification around"
    elif planet == "Ketu":
        effect = "can sharpen focus on" if house in GOCHARA_GUIDANCE[planet]["favorable"] else "can encourage detachment from"
    return (
        f"{planet} in {position['rashi_short']} falls in house {house} from the Moon and {effect} "
        f"{HOUSE_MEANINGS[house]}"
    )


def _category_forecast(category: str, sign: str, jan: dict, jul: dict, dec: dict, r_idx: int) -> str:
    """Build category advice from actual sampled transit placements and sign houses."""
    houses = {
        label: {name: _transit_house(month[name]["sign_index"], r_idx) for name in ("Jupiter", "Saturn", "Rahu", "Ketu", "Venus", "Mercury", "Mars", "Sun")}
        for label, month in (("January", jan), ("July", jul), ("December", dec))
    }
    category_planets = {
        "love": ("Venus", "Jupiter", "Saturn"),
        "marriage": ("Venus", "Saturn", "Rahu", "Ketu"),
        "career": ("Saturn", "Rahu", "Jupiter"),
        "business": ("Mercury", "Jupiter", "Saturn"),
        "finance": ("Jupiter", "Saturn", "Rahu"),
        "family": ("Jupiter", "Ketu", "Saturn"),
        "health": ("Saturn", "Mars", "Sun"),
        "education": ("Jupiter", "Mercury", "Saturn"),
    }
    action_by_category = {
        "love": "Make space for honest conversation and shared time; do not assume silence means agreement.",
        "marriage": "Discuss money, household work, and timelines before they become points of friction.",
        "career": "Use measurable deliverables and documented follow-through to build credibility.",
        "business": "Check cash flow, delivery dates, and contract terms before scaling an offer.",
        "finance": "Keep a written budget and avoid treating a favorable period as a guarantee of returns.",
        "family": "Set practical expectations with relatives and share responsibilities explicitly.",
        "health": "Use steady sleep, movement, and routine preventive care; these transits are not a diagnosis.",
        "education": "Break study into review blocks and seek feedback from a qualified teacher.",
    }
    labels = {"love": "Love", "marriage": "Marriage", "career": "Career", "business": "Business", "finance": "Finance", "family": "Family", "health": "Health", "education": "Education"}
    details = []
    for planet in category_planets[category]:
        before, mid, after = (houses[label][planet] for label in ("January", "July", "December"))
        movement = f"{planet} is read through houses {before}, {mid}, and {after} at the January, July, and December checkpoints"
        if planet == "Jupiter":
            interpretation = GOCHARA_GUIDANCE[planet]["good"] if mid in GOCHARA_GUIDANCE[planet]["favorable"] else GOCHARA_GUIDANCE[planet]["mixed"]
        elif planet == "Saturn":
            interpretation = GOCHARA_GUIDANCE[planet]["good"] if mid in GOCHARA_GUIDANCE[planet]["favorable"] else GOCHARA_GUIDANCE[planet]["mixed"]
        elif planet in {"Rahu", "Ketu"}:
            interpretation = GOCHARA_GUIDANCE[planet]["good"] if mid in GOCHARA_GUIDANCE[planet]["favorable"] else GOCHARA_GUIDANCE[planet]["mixed"]
        else:
            interpretation = f"its July checkpoint emphasizes {HOUSE_MEANINGS[mid]}"
        details.append(f"{movement}; {interpretation}")
    return (
        f"{labels[category]} for {sign} in 2027: "
        + ". ".join(details)
        + f". Practical step: {action_by_category[category]}"
    )


def _monthly_prediction_text(meta: dict, month_data: dict, positions: dict, houses: dict, clauses: dict, retro: list[str]) -> str:
    """Compose a monthly reading with rotating, placement-led prose structures."""
    sign = meta["sanskrit"]
    month = month_data["month_name"]
    ruler = meta["ruler"]
    ruler_clause = clauses[ruler]
    style = ((meta["number"] - 1) * 7 + month_data["month"] - 1) % 6
    if style == 0:
        text = (
            f"{month} for {sign} opens with {clauses['Sun']}; {clauses['Mars']}, while {clauses['Mercury']}. "
            f"In close ties and shared plans, {clauses['Venus']}; {clauses['Jupiter']}. "
            f"Longer-running pressures come from {clauses['Saturn']}, alongside {clauses['Rahu']} and {clauses['Ketu']}."
        )
    elif style == 1:
        text = (
            f"For {sign}, the month's clearest personal lever is {ruler_clause}; use it to direct the Sun's attention to {HOUSE_MEANINGS[houses['Sun']]}. "
            f"Jupiter in house {houses['Jupiter']} can {('broaden options' if houses['Jupiter'] in GOCHARA_GUIDANCE['Jupiter']['favorable'] else 'ask for patience')} around {HOUSE_MEANINGS[houses['Jupiter']]}, while {clauses['Saturn']}. "
            f"Keep decisions grounded as {clauses['Mercury']}; {clauses['Venus']}. The Rahu-Ketu axis falls across houses {houses['Rahu']}/{houses['Ketu']}, so {HOUSE_ACTIONS[houses['Rahu']].lower()}"
        )
    elif style == 2:
        text = (
            f"{month} puts {HOUSE_MEANINGS[houses['Sun']]} in view for {sign}: {clauses['Sun']}. "
            f"Work and follow-through need a different tempo because {clauses['Mars']}; Mercury in house {houses['Mercury']} favors clear notes and checked details. "
            f"For growth, weigh {clauses['Jupiter']} against Saturn's demand to handle {HOUSE_MEANINGS[houses['Saturn']]} patiently. "
            f"Venus, Rahu, and Ketu occupy houses {houses['Venus']}, {houses['Rahu']}, and {houses['Ketu']}; {HOUSE_ACTIONS[houses['Venus']]}"
        )
    elif style == 3:
        text = (
            f"The relationship and resource story for {sign} in {month} begins with Venus in house {houses['Venus']} ({positions['Venus']['rashi_short']}), which brings {HOUSE_MEANINGS[houses['Venus']]} forward. "
            f"Jupiter in house {houses['Jupiter']} offers {'support for' if houses['Jupiter'] in GOCHARA_GUIDANCE['Jupiter']['favorable'] else 'a reason to pace'} {HOUSE_MEANINGS[houses['Jupiter']]}; Saturn asks for steady work on {HOUSE_MEANINGS[houses['Saturn']]}. "
            f"The Sun and {ruler} emphasize houses {houses['Sun']} and {houses[ruler]}; {HOUSE_ACTIONS[houses['Sun']]} "
            f"Rahu and Ketu activate houses {houses['Rahu']}/{houses['Ketu']}, so verify a strong impulse before acting."
        )
    elif style == 4:
        text = (
            f"For {sign} during {month}, Saturn's house {houses['Saturn']} placement makes {HOUSE_MEANINGS[houses['Saturn']]} a slow-build priority; {clauses['Saturn']}. "
            f"Jupiter occupies house {houses['Jupiter']} in {positions['Jupiter']['rashi_short']} and {('supports' if houses['Jupiter'] in GOCHARA_GUIDANCE['Jupiter']['favorable'] else 'asks you to review')} {HOUSE_MEANINGS[houses['Jupiter']]}. "
            f"Act on the Sun's house {houses['Sun']} spotlight with care: {clauses['Mars']}, and {clauses['Mercury']}. "
            f"The node axis spans {houses['Rahu']}/{houses['Ketu']}; {HOUSE_ACTIONS[houses['Rahu']]}"
        )
    else:
        text = (
            f"{sign}'s {month} emphasis combines Jupiter's house {houses['Jupiter']} opportunities in {HOUSE_MEANINGS[houses['Jupiter']]} with the ruler's placement: {ruler_clause}. "
            f"The Sun calls for attention to {HOUSE_MEANINGS[houses['Sun']]}, while Venus in house {houses['Venus']} draws focus to {HOUSE_MEANINGS[houses['Venus']]}. "
            f"For learning, negotiations, or schedules, {clauses['Mercury']}; Mars adds urgency to {HOUSE_MEANINGS[houses['Mars']]}. "
            f"Saturn holds the line in house {houses['Saturn']}, and Rahu/Ketu occupy {houses['Rahu']}/{houses['Ketu']}; {HOUSE_ACTIONS[houses['Saturn']]}"
        )
    if retro:
        text += f" In {month} for {sign}, review rather than rush while {', '.join(retro)} are retrograde at the monthly checkpoint."
    return text


def _scope_monthly_sentences(text: str, sign: str, month: str) -> str:
    """Keep each sentence identifiable to its own Rashi/month forecast."""
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    scoped = []
    for sentence in sentences:
        if sign.casefold() not in sentence.casefold() or month.casefold() not in sentence.casefold():
            sentence = f"In {month} for {sign}, {sentence[:1].lower()}{sentence[1:]}"
        scoped.append(sentence)
    return " ".join(scoped)


def _house_lord(vedic: dict, house_num: int) -> tuple[str, dict | None]:
    houses = vedic.get("houses") or []
    h = next((x for x in houses if x["house"] == house_num), None)
    if not h:
        return "Unknown", None
    lord_name = h["lord"]
    lord_planet = next((p for p in vedic.get("planets") or [] if p["name"] == lord_name), None)
    return lord_name, lord_planet


def _planets_in_house(vedic: dict, house_num: int) -> list[dict]:
    return [p for p in (vedic.get("planets") or []) if p.get("house") == house_num]


def _planet_by_name(vedic: dict, name: str) -> dict | None:
    return next((p for p in (vedic.get("planets") or []) if p["name"] == name), None)


def _format_occupants(planets: list[dict]) -> str:
    if not planets:
        return "unoccupied (governed primarily by its house lord)"
    return ", ".join(
        f"{p['name']} ({p['degree']}°{p['arcminute']:02d}' {p['rashi_short']}{' [R]' if p.get('retrograde') and p['name'] not in ('Rahu','Ketu') else ''})"
        for p in planets
    )


def _transit_house(transit_sign_idx: int, base_sign_idx: int | None) -> int | None:
    if base_sign_idx is None:
        return None
    return ((transit_sign_idx - base_sign_idx) % 12) + 1


def _vedic_transit_aspects(planet_name: str, transit_house_num: int) -> set[int]:
    if planet_name == "Jupiter":
        offsets = {5, 7, 9}
    elif planet_name == "Saturn":
        offsets = {3, 7, 10}
    elif planet_name == "Mars":
        offsets = {4, 7, 8}
    elif planet_name in {"Rahu", "Ketu"}:
        offsets = {5, 7, 9}
    else:
        offsets = {7}
    return {((transit_house_num + off - 2) % 12) + 1 for off in offsets}


def _describe_house_basis(vedic: dict, house_num: int, key_planet_name: str) -> dict:
    lord_name, lord_planet = _house_lord(vedic, house_num)
    occupants = _planets_in_house(vedic, house_num)
    key_p = _planet_by_name(vedic, key_planet_name)
    house_obj = next((h for h in (vedic.get("houses") or []) if h["house"] == house_num), None)
    sign_label = house_obj["sanskrit_sign"] if house_obj else "Calculated Sign"
    lord_desc = (
        f"{lord_name} placed in House {lord_planet['house']} ({lord_planet['rashi_short']}, {lord_planet['nakshatra']} Pada {lord_planet['pada']})"
        if lord_planet
        else lord_name
    )
    key_desc = (
        f"{key_p['name']} in House {key_p['house']} ({key_p['rashi_short']} · {key_p['nakshatra']} Pada {key_p['pada']})"
        if key_p
        else key_planet_name
    )
    return {
        "house": house_num,
        "sign_label": sign_label,
        "lord_name": lord_name,
        "lord_planet": lord_planet,
        "lord_desc": lord_desc,
        "occupants": occupants,
        "occupants_desc": _format_occupants(occupants),
        "key_planet": key_p,
        "key_desc": key_desc,
    }


SIGN_TEMPERAMENT = {
    0: {"element": "Fire", "modality": "Movable (Chara)", "style": "direct, pioneering, and action-oriented", "color": "Coral Red & Saffron"},
    1: {"element": "Earth", "modality": "Fixed (Sthira)", "style": "steady, tactile, and value-conscious", "color": "Ivory White & Soft Emerald"},
    2: {"element": "Air", "modality": "Dual (Dwiswabhava)", "style": "curious, communicative, and mentally agile", "color": "Leaf Green & Warm Yellow"},
    3: {"element": "Water", "modality": "Movable (Chara)", "style": "intuitive, protective, and emotionally perceptive", "color": "Pearl White & Silver"},
    4: {"element": "Fire", "modality": "Fixed (Sthira)", "style": "expressive, dignified, and warm-hearted", "color": "Gold & Amber"},
    5: {"element": "Earth", "modality": "Dual (Dwiswabhava)", "style": "analytical, craft-focused, and discerning", "color": "Olive Green & Cream"},
    6: {"element": "Air", "modality": "Movable (Chara)", "style": "diplomatic, balanced, and partnership-minded", "color": "Pastel Blue & Ivory"},
    7: {"element": "Water", "modality": "Fixed (Sthira)", "style": "intense, observant, and deeply committed", "color": "Deep Maroon & Copper"},
    8: {"element": "Fire", "modality": "Dual (Dwiswabhava)", "style": "philosophical, expansive, and truth-seeking", "color": "Turmeric Gold & Ochre"},
    9: {"element": "Earth", "modality": "Movable (Chara)", "style": "structured, patient, and goal-driven", "color": "Indigo & Slate"},
    10: {"element": "Air", "modality": "Fixed (Sthira)", "style": "independent, systematic, and community-aware", "color": "Sapphire Blue & Violet"},
    11: {"element": "Water", "modality": "Dual (Dwiswabhava)", "style": "empathetic, imaginative, and contemplative", "color": "Seafoam & Warm Gold"},
}

NAKSHATRA_QUALITY = {
    "Ashwini": "swift initiative, healing instincts, and fresh starts",
    "Bharani": "creative endurance, responsibility, and transformative willpower",
    "Krittika": "sharp discernment, purification, and protective resolve",
    "Rohini": "steady growth, aesthetic grace, and magnetic warmth",
    "Mrigashira": "gentle curiosity, investigative grace, and adaptability",
    "Ardra": "mental intensity, breakthrough clarity, and emotional honesty",
    "Punarvasu": "renewal, optimistic resilience, and nurturing wisdom",
    "Pushya": "nourishing leadership, patience, and dharmic dependability",
    "Ashlesha": "penetrating insight, strategic focus, and quiet self-protection",
    "Magha": "ancestral dignity, noble confidence, and leadership presence",
    "Purva Phalguni": "creative joy, social warmth, and appreciation of beauty",
    "Uttara Phalguni": "honorable partnerships, steady service, and generosity",
    "Hasta": "skillful craftsmanship, dexterity, and practical resourcefulness",
    "Chitra": "architectural vision, artistic poise, and radiant precision",
    "Swati": "independent movement, diplomacy, and flexible strength",
    "Vishakha": "single-pointed ambition, devotion, and milestone focus",
    "Anuradha": "loyal friendship, cooperative harmony, and quiet perseverance",
    "Jyeshtha": "protective maturity, strategic depth, and responsible authority",
    "Mula": "root-level inquiry, truthfulness, and fearless renewal",
    "Purva Ashadha": "invincible conviction, inspiration, and persuasive flow",
    "Uttara Ashadha": "enduring integrity, principled victory, and patient poise",
    "Shravana": "attentive listening, scholarly absorption, and wise connection",
    "Dhanishta": "rhythmic coordination, resourcefulness, and shared momentum",
    "Shatabhisha": "independent research, restorative depth, and holistic sight",
    "Purva Bhadrapada": "idealistic vision, transformative drive, and deep reflection",
    "Uttara Bhadrapada": "calm steadiness, compassionate wisdom, and spiritual poise",
    "Revati": "gentle guidance, safe completion, and empathetic intuition",
}

PADA_FOCUS = {
    1: "Dharma Pada (initiating with principle and clarity)",
    2: "Artha Pada (grounding ideas into practical, tangible value)",
    3: "Kama Pada (connecting through dialogue, adaptability, and collaboration)",
    4: "Moksha Pada (trusting intuition, depth, and thoughtful reflection)",
}

TARA_BALA_TABLE = {
    1: ("Janma Tara", "Mixed", "Heightens personal sensitivity; keep decisions measured and avoid rushing commitments."),
    2: ("Sampat Tara", "Highly Favorable", "Supports financial clarity, constructive talks, and material progress."),
    3: ("Vipat Tara", "Cautious", "Calls for extra verification in travel, messages, and schedules."),
    4: ("Kshema Tara", "Favorable", "Brings emotional steadiness, domestic comfort, and safe forward steps."),
    5: ("Pratyak Tara", "Moderate", "Favors reviewing existing tasks, editing work, and clearing bottlenecks."),
    6: ("Sadhana Tara", "Highly Favorable", "Energizes steady execution, skill-building, and completing key goals."),
    7: ("Naidhana Tara", "Mindful", "Suggests lower-key pacing, avoiding friction, and protecting restorative rest."),
    8: ("Mitra Tara", "Favorable", "Opens cooperative support, friendly exchanges, and smooth teamwork."),
    9: ("Parama Mitra Tara", "Highly Favorable", "Aligns intuition, mentorship, and harmonious creative flow."),
}

GOCHARA_FAVORABLE_ALL = {
    "Sun": {3, 6, 10, 11},
    "Moon": {1, 3, 6, 7, 10, 11},
    "Mars": {3, 6, 11},
    "Mercury": {2, 4, 6, 8, 10, 11},
    "Jupiter": {2, 5, 7, 9, 11},
    "Venus": {1, 2, 3, 4, 5, 8, 9, 11, 12},
    "Saturn": {3, 6, 11},
    "Rahu": {3, 6, 10, 11},
    "Ketu": {3, 6, 11},
}

PLANET_COLOR_DAY = {
    "Sun": ("Sunday", "Warm Gold & Ruby Saffron"),
    "Moon": ("Monday", "Pearl White & Silver"),
    "Mars": ("Tuesday", "Terracotta & Coral"),
    "Mercury": ("Wednesday", "Emerald Green"),
    "Jupiter": ("Thursday", "Saffron Yellow & Cream"),
    "Venus": ("Friday", "Ivory & Pastel Rose"),
    "Saturn": ("Saturday", "Deep Indigo & Charcoal"),
    "Rahu": ("Saturday", "Smoky Blue & Slate"),
    "Ketu": ("Tuesday", "Warm Ochre & Sandalwood"),
}

VARA_LORDS = ["Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Sun"]  # weekday() 0=Mon..6=Sun
CHALDEAN_ORDER = ["Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon"]


def _lord_house_nature(house_num: int | None) -> str:
    if house_num is None:
        return "natal balance"
    if house_num in {1, 5, 9}:
        return f"Trikona House {house_num} ({HOUSE_MEANINGS[house_num]}), lending natural grace and purpose"
    if house_num in {4, 7, 10}:
        return f"Kendra House {house_num} ({HOUSE_MEANINGS[house_num]}), giving tangible structure and visibility"
    if house_num in {3, 6, 11}:
        return f"Upachaya House {house_num} ({HOUSE_MEANINGS[house_num]}), strengthening steadily through consistent effort"
    if house_num == 2:
        return f"House 2 ({HOUSE_MEANINGS[2]}), linking outcomes to values, speech, and steady savings"
    return f"House {house_num} ({HOUSE_MEANINGS[house_num]}), inviting inward reflection, research, and careful pacing"


def _houses_ruled_by(vedic: dict, planet_name: str) -> list[int]:
    return [h["house"] for h in (vedic.get("houses") or []) if h.get("lord") == planet_name]


def _tara_bala_info(birth_nakshatra: str, transit_nakshatra: str) -> dict:
    nak_names = [n[0] for n in NAKSHATRAS]
    try:
        b_idx = nak_names.index(birth_nakshatra)
        t_idx = nak_names.index(transit_nakshatra)
    except ValueError:
        return {"number": 1, "name": "Janma Tara", "quality": "Moderate", "description": "Stay centered in your own rhythm today."}
    count = ((t_idx - b_idx) % 27) + 1
    tara_num = ((count - 1) % 9) + 1
    name, quality, desc = TARA_BALA_TABLE[tara_num]
    return {"number": tara_num, "name": name, "quality": quality, "description": desc, "count": count}


def _solar_times_and_horas(day: date, lat: float | None, lon: float | None, tz_name: str | None, benefic_lords: list[str]) -> dict:
    try:
        zone = ZoneInfo(tz_name) if tz_name else timezone.utc
    except ZoneInfoNotFoundError:
        zone = timezone.utc

    local_mid = datetime.combine(day, time(12, 0), tzinfo=zone)
    offset_hours = (local_mid.utcoffset().total_seconds() / 3600.0) if local_mid.utcoffset() else 0.0

    # Approximate sunrise/sunset and solar noon using astronomical declination + hour angle
    n = day.timetuple().tm_yday
    gamma = 2.0 * math.pi / 365.0 * (n - 1)
    eqtime = 229.18 * (
        0.000075
        + 0.001868 * math.cos(gamma)
        - 0.032077 * math.sin(gamma)
        - 0.014615 * math.cos(2 * gamma)
        - 0.040849 * math.sin(2 * gamma)
    )
    decl = (
        0.006918
        - 0.399912 * math.cos(gamma)
        + 0.070257 * math.sin(gamma)
        - 0.006758 * math.cos(2 * gamma)
        + 0.000907 * math.sin(2 * gamma)
        - 0.002697 * math.cos(3 * gamma)
        + 0.00148 * math.sin(3 * gamma)
    )

    lat_val = lat if lat is not None else 20.0
    lon_val = lon if lon is not None else offset_hours * 15.0
    solar_noon_min = 720.0 - 4.0 * lon_val - eqtime + offset_hours * 60.0

    lat_rad = math.radians(max(-65.0, min(65.0, lat_val)))
    zenith_rad = math.radians(90.833)
    cos_ha = (math.cos(zenith_rad) / (math.cos(lat_rad) * math.cos(decl))) - math.tan(lat_rad) * math.tan(decl)
    cos_ha = max(-0.99, min(0.99, cos_ha))
    ha_deg = math.degrees(math.acos(cos_ha))

    sunrise_min = solar_noon_min - 4.0 * ha_deg
    sunset_min = solar_noon_min + 4.0 * ha_deg

    base_midnight = datetime.combine(day, time(0, 0), tzinfo=zone)
    sunrise_dt = base_midnight + timedelta(minutes=sunrise_min)
    sunset_dt = base_midnight + timedelta(minutes=sunset_min)
    solar_noon_dt = base_midnight + timedelta(minutes=solar_noon_min)

    abhijit_start = solar_noon_dt - timedelta(minutes=24)
    abhijit_end = solar_noon_dt + timedelta(minutes=24)

    vara_lord = VARA_LORDS[day.weekday()]
    start_idx = CHALDEAN_ORDER.index(vara_lord)
    day_hora_len = (sunset_dt - sunrise_dt) / 12.0
    night_hora_len = (timedelta(hours=24) - (sunset_dt - sunrise_dt)) / 12.0

    benefic_set = set(benefic_lords)
    favorable_horas = []
    for h_idx in range(18):  # daytime 12 horas + evening 6 horas
        lord = CHALDEAN_ORDER[(start_idx + h_idx) % 7]
        if h_idx < 12:
            h_start = sunrise_dt + day_hora_len * h_idx
            h_end = sunrise_dt + day_hora_len * (h_idx + 1)
        else:
            n_idx = h_idx - 12
            h_start = sunset_dt + night_hora_len * n_idx
            h_end = sunset_dt + night_hora_len * (n_idx + 1)
        if lord in benefic_set and len(favorable_horas) < 3:
            favorable_horas.append(
                {
                    "label": f"{lord} Hora",
                    "window": f"{h_start.strftime('%H:%M')} – {h_end.strftime('%H:%M')}",
                    "lord": lord,
                    "reason": f"Ruled by {lord}, a supportive lord in your natal chart.",
                }
            )

    windows = [
        {
            "label": "Abhijit Muhurta (Solar Midday)",
            "window": f"{abhijit_start.strftime('%H:%M')} – {abhijit_end.strftime('%H:%M')}",
            "lord": "Sun / Vishnu",
            "reason": "Calculated local solar noon window at your coordinates; traditionally auspicious for key decisions.",
        },
        *favorable_horas,
    ]
    return {
        "vara_lord": vara_lord,
        "sunrise": sunrise_dt.strftime("%H:%M"),
        "sunset": sunset_dt.strftime("%H:%M"),
        "solar_noon": solar_noon_dt.strftime("%H:%M"),
        "timezone_label": tz_name or "UTC",
        "windows": windows,
    }


def generate_personal_horoscope(chart_data: dict, birth_meta: dict) -> dict:
    """Generate an individual Personal Horoscope strictly from the user's calculated birth chart and live JPL DE421 transits."""
    vedic = chart_data.get("vedic") or {}
    lagna = vedic.get("lagna") or {}
    rashi = vedic.get("rashi") or {}
    if not lagna or not rashi:
        return {"status": "unavailable", "reason": "Vedic Lagna and Janma Rashi could not be computed for this chart."}

    now_utc = datetime.now(timezone.utc)
    tz_name = birth_meta.get("timezone") or "UTC"
    try:
        local_now = now_utc.astimezone(ZoneInfo(tz_name))
    except ZoneInfoNotFoundError:
        local_now = now_utc
    today_local = local_now.date()

    lagna_idx = lagna["sign_index"]
    moon_idx = rashi["sign_index"]
    dasha = dasha_on_date(vedic.get("mahadasha") or [], today_local)
    md_lord = dasha["mahadasha"]
    ad_lord = dasha["antardasha"]
    md_planet = _planet_by_name(vedic, md_lord)
    ad_planet = _planet_by_name(vedic, ad_lord)
    md_houses = _houses_ruled_by(vedic, md_lord)
    ad_houses = _houses_ruled_by(vedic, ad_lord)

    live_snap = sidereal_snapshot_at(now_utc)
    if live_snap.get("status") != "calculated":
        return {"status": "unavailable", "reason": live_snap.get("reason", "Live JPL DE421 ephemeris unavailable.")}
    live_sky = sky_snapshot(now_utc)
    live_all_planets = live_snap.get("planets") or []
    live_planets = {p["name"]: p for p in live_all_planets}

    natal_planets = vedic.get("planets") or []

    # Enrich all 9 live transit planets relative to THIS user's Lagna & Janma Rashi
    current_planetary_positions = []
    benefic_transits = []
    caution_transits = []
    active_drishti = []

    for tp in live_all_planets:
        pname = tp["name"]
        h_lagna = _transit_house(tp["sign_index"], lagna_idx)
        h_moon = _transit_house(tp["sign_index"], moon_idx)
        fav_set = GOCHARA_FAVORABLE_ALL.get(pname, set())
        is_fav = h_moon in fav_set
        is_kendra_trikona = h_lagna in {1, 4, 5, 7, 9, 10}
        if is_fav:
            gochara_status = "Favorable"
        elif is_kendra_trikona:
            gochara_status = "Balanced"
        else:
            gochara_status = "Mindful"

        retro_txt = " (Retrograde)" if tp.get("retrograde") and pname not in {"Rahu", "Ketu"} else ""
        influence = (
            f"{pname}{retro_txt} in {tp['rashi_short']} ({tp['nakshatra']} Pada {tp['pada']}) activates "
            f"House {h_lagna} from Lagna ({HOUSE_MEANINGS[h_lagna]}) and House {h_moon} from Janma Rashi."
        )
        entry = {
            "name": pname,
            "vedic_name": tp["vedic_name"],
            "sidereal_sign": tp["sidereal_sign"],
            "rashi_short": tp["rashi_short"],
            "degree": tp["degree"],
            "arcminute": tp["arcminute"],
            "sidereal_label": tp["sidereal_label"],
            "nakshatra": tp["nakshatra"],
            "pada": tp["pada"],
            "retrograde": tp["retrograde"],
            "house_from_lagna": h_lagna,
            "house_from_moon": h_moon,
            "gochara_status": gochara_status,
            "influence": influence,
        }
        current_planetary_positions.append(entry)
        if is_fav:
            benefic_transits.append(f"{pname} in House {h_moon} from Moon / House {h_lagna} from Lagna ({tp['rashi_short']})")
        elif h_moon in {6, 8, 12}:
            caution_transits.append(f"{pname} in House {h_moon} from Moon ({tp['rashi_short']})")

        if h_lagna is not None:
            aspect_houses = _vedic_transit_aspects(pname, h_lagna)
            touched = [np["name"] for np in natal_planets if np.get("house") in aspect_houses]
            if touched:
                active_drishti.append(
                    f"Transit {pname} (House {h_lagna}) aspects your natal {', '.join(touched)}"
                )

    sun_live = live_planets.get("Sun")
    moon_live = live_planets.get("Moon")
    mars_live = live_planets.get("Mars")
    mer_live = live_planets.get("Mercury")
    jup_live = live_planets.get("Jupiter")
    ven_live = live_planets.get("Venus")
    sat_live = live_planets.get("Saturn")

    def _lh(p):
        return _transit_house(p["sign_index"], lagna_idx) if p else None

    def _mh(p):
        return _transit_house(p["sign_index"], moon_idx) if p else None

    sun_h, moon_h, mars_h, mer_h, jup_h, ven_h, sat_h = (
        _lh(sun_live), _lh(moon_live), _lh(mars_live), _lh(mer_live), _lh(jup_live), _lh(ven_live), _lh(sat_live)
    )
    moon_moon_h = _mh(moon_live)
    jup_moon_h = _mh(jup_live)
    sat_moon_h = _mh(sat_live)
    ven_moon_h = _mh(ven_live)

    tara_bala = _tara_bala_info(rashi["nakshatra"], moon_live["nakshatra"]) if moon_live else {}
    chandra_status = (
        "Favorable" if moon_moon_h in {1, 3, 6, 7, 10, 11}
        else ("Mindful (Chandrashtama)" if moon_moon_h == 8 else ("Mindful" if moon_moon_h in {4, 12} else "Moderate"))
    )
    chandra_bala = {
        "transit_moon_rashi": moon_live["sidereal_sign"] if moon_live else None,
        "transit_moon_nakshatra": f"{moon_live['nakshatra']} (Pada {moon_live['pada']})" if moon_live else None,
        "house_from_moon": moon_moon_h,
        "house_from_lagna": moon_h,
        "status": chandra_status,
        "summary": (
            f"Transit Moon in {moon_live['rashi_short']} sits in House {moon_moon_h} from your Janma Rashi "
            f"and House {moon_h} from your {lagna['rashi_short']} Lagna ({chandra_status})."
            if moon_live else ""
        ),
    }

    h1 = _describe_house_basis(vedic, 1, "Sun")
    h2 = _describe_house_basis(vedic, 2, "Jupiter")
    h4 = _describe_house_basis(vedic, 4, "Moon")
    h5 = _describe_house_basis(vedic, 5, "Venus")
    h6 = _describe_house_basis(vedic, 6, "Saturn")
    h7 = _describe_house_basis(vedic, 7, "Venus")
    h9 = _describe_house_basis(vedic, 9, "Jupiter")
    h10 = _describe_house_basis(vedic, 10, "Saturn")
    h11 = _describe_house_basis(vedic, 11, "Mercury")

    lagna_temp = SIGN_TEMPERAMENT.get(lagna_idx, SIGN_TEMPERAMENT[0])
    rashi_temp = SIGN_TEMPERAMENT.get(moon_idx, SIGN_TEMPERAMENT[0])
    nak_qual = NAKSHATRA_QUALITY.get(rashi["nakshatra"], "balanced perception and adaptability")
    pada_qual = PADA_FOCUS.get(rashi["pada"], "balanced personal expression")

    lagna_lord_live = live_planets.get(lagna["lord"])
    lagna_lord_transit_h = _lh(lagna_lord_live)
    rashi_lord = RASHI_LORDS[moon_idx]
    rashi_lord_live = live_planets.get(rashi_lord)
    rashi_lord_transit_h = _lh(rashi_lord_live)

    benefic_lords = list(dict.fromkeys([
        lagna["lord"],
        h9["lord_name"],
        h5["lord_name"],
        rashi_lord,
        ad_lord,
    ]))
    timing_data = _solar_times_and_horas(
        today_local,
        birth_meta.get("latitude"),
        birth_meta.get("longitude"),
        tz_name,
        benefic_lords,
    )

    favorable_days = list(dict.fromkeys(
        PLANET_COLOR_DAY[g][0] for g in [lagna["lord"], h9["lord_name"], h5["lord_name"], ad_lord] if g in PLANET_COLOR_DAY
    ))
    favorable_colors = list(dict.fromkeys(
        [lagna_temp["color"], rashi_temp["color"], PLANET_COLOR_DAY.get(ad_lord, ("", "Warm Gold"))[1]]
    ))

    md_house_txt = f"House {md_planet['house']} ({md_planet['rashi_short']})" if md_planet else "your natal chart"
    ad_house_txt = f"House {ad_planet['house']} ({ad_planet['rashi_short']})" if ad_planet else "your natal chart"
    md_ruled_txt = f"Houses {', '.join(str(x) for x in md_houses)}" if md_houses else "key chart themes"
    ad_ruled_txt = f"Houses {', '.join(str(x) for x in ad_houses)}" if ad_houses else "supporting themes"

    # Build user-specific gender phrasing if provided (respectful, factual, never stereotyping)
    gender_val = birth_meta.get("gender")
    gender_note = f" (profile registered as {gender_val})" if gender_val else ""

    daily_chandrashtama = (
        "Because the Moon is in your 8th house from Janma Rashi today (Chandrashtama), avoid impulsive confrontations and focus on quiet completion."
        if moon_moon_h == 8
        else (
            f"Moon in House {moon_moon_h} from your Janma Rashi encourages constructive action in {HOUSE_MEANINGS[moon_h]}."
            if moon_h else ""
        )
    )

    sections = [
        {
            "key": "daily_horoscope",
            "title": "Personalized Daily Horoscope",
            "basis": (
                f"Today ({today_local.isoformat()}) · Vara: {timing_data['vara_lord']} · "
                f"Transit Moon: {moon_live['rashi_short']} (H{moon_h} Lagna / H{moon_moon_h} Rashi) · "
                f"{tara_bala.get('name', 'Tara Bala')} ({tara_bala.get('quality', '')})"
            ),
            "prediction": (
                f"For your {lagna['sanskrit_sign']} Lagna and {rashi['sanskrit_sign']} Janma Rashi ({rashi['nakshatra']} Pada {rashi['pada']}){gender_note}, "
                f"today's transit Moon moves through {moon_live['sidereal_sign']} ({moon_live['nakshatra']} Nakshatra), placing your {tara_bala.get('name')} "
                f"({tara_bala.get('quality')}) in effect: {tara_bala.get('description')} "
                f"With your Lagna lord {lagna['lord']} currently transiting House {lagna_lord_transit_h} ({lagna_lord_live['rashi_short']}, {HOUSE_MEANINGS[lagna_lord_transit_h]}) "
                f"and the Sun illuminating House {sun_h} ({sun_live['rashi_short']}), your sharpest focus today lies in {HOUSE_MEANINGS[sun_h]}. "
                f"{daily_chandrashtama} Meanwhile, your active {md_lord}–{ad_lord} Dasha activates {md_ruled_txt} and {ad_ruled_txt} in your natal chart."
            ),
        },
        {
            "key": "career_finance",
            "title": "Career & Finance Insights",
            "basis": (
                f"10th House: {h10['sign_label']} (Lord {h10['lord_desc']}) · 2nd: {h2['sign_label']} · "
                f"11th: {h11['sign_label']} · Transit Saturn H{sat_h} & Jupiter H{jup_h}"
            ),
            "prediction": (
                f"Your career engine combines a {h10['sign_label']} 10th house ({h10['occupants_desc']}) with 10th lord {h10['lord_desc']} "
                f"positioned in {_lord_house_nature(h10['lord_planet']['house'] if h10['lord_planet'] else None)}. "
                f"Financially, 2nd lord {h2['lord_desc']} and 11th lord {h11['lord_desc']} connect earnings to {HOUSE_MEANINGS[h11['lord_planet']['house']] if h11['lord_planet'] else 'steady networks'}. "
                f"Right now, transit Saturn in House {sat_h} ({sat_live['rashi_short']}) demands precision in {HOUSE_MEANINGS[sat_h]}, "
                f"while transit Jupiter in House {jup_h} ({jup_live['rashi_short']}, House {jup_moon_h} from Moon) "
                f"{'expands mentorship and revenue opportunities' if jup_moon_h in GOCHARA_FAVORABLE_ALL['Jupiter'] else 'rewards prudent budgeting and long-term skill consolidation'} "
                f"alongside Mercury in House {mer_h} ({mer_live['rashi_short']}{' [R]' if mer_live['retrograde'] else ''})."
            ),
        },
        {
            "key": "love_relationships",
            "title": "Love & Relationship Insights",
            "basis": (
                f"5th House: {h5['sign_label']} (Lord {h5['lord_name']}) · 7th House: {h7['sign_label']} (Lord {h7['lord_name']}) · "
                f"Venus in H{h7['key_planet']['house'] if h7['key_planet'] else '—'} · Transit Venus H{ven_h}"
            ),
            "prediction": (
                f"Romantic expression in your chart is shaped by 5th house {h5['sign_label']} ({h5['occupants_desc']}) and 5th lord {h5['lord_desc']}, "
                f"while committed partnerships rest on 7th house {h7['sign_label']} ({h7['occupants_desc']}) and 7th lord {h7['lord_desc']}. "
                f"Natal Venus in {h7['key_planet']['rashi_short'] if h7['key_planet'] else '—'} (House {h7['key_planet']['house'] if h7['key_planet'] else '—'}, "
                f"D9 Navamsa {h7['key_planet']['navamsa_sanskrit_sign'] if h7['key_planet'] else '—'}) reflects a {rashi_temp['style']} emotional rhythm. "
                f"Currently, transit Venus moves through House {ven_h} ({ven_live['rashi_short']}, House {ven_moon_h} from Moon) and Mars transits House {mars_h} ({mars_live['rashi_short']}), "
                f"{'creating warm openness for heartfelt conversations and shared plans' if ven_moon_h in GOCHARA_FAVORABLE_ALL['Venus'] else 'encouraging patience, clear boundaries, and unhurried listening'} "
                f"under your {md_lord}–{ad_lord} cycle."
            ),
        },
        {
            "key": "health_wellbeing",
            "title": "Health & Wellbeing Insights",
            "basis": (
                f"Lagna: {lagna['rashi_short']} ({lagna_temp['element']}) · Lagna Lord: {h1['lord_desc']} · "
                f"6th House: {h6['sign_label']} · Transit Saturn H{sat_h} & Mars H{mars_h}"
            ),
            "prediction": (
                f"With {lagna['sanskrit_sign']} Lagna ({lagna_temp['element']}, {lagna_temp['modality']}), your baseline constitution is {lagna_temp['style']}, "
                f"anchored by Lagna lord {h1['lord_desc']} and 6th house {h6['sign_label']} ({h6['occupants_desc']}). "
                f"Natal Sun in House {h1['key_planet']['house'] if h1['key_planet'] else '—'} ({h1['key_planet']['rashi_short'] if h1['key_planet'] else '—'}) "
                f"and Moon in House {rashi['house']} ({rashi['nakshatra']}) indicate that mental calm and sleep regularity directly govern physical stamina. "
                f"With transit Mars in House {mars_h} and transit Saturn in House {sat_h} (House {sat_moon_h} from Moon), "
                f"{'channel high physical drive into balanced movement without over-exertion' if mars_h in {1, 6, 8, 12} else 'maintain steady hydration, posture care, and unhurried recovery intervals'}."
            ),
        },
        {
            "key": "favorable_timing",
            "title": "Favorable Time & Planetary Influences",
            "basis": (
                f"Vara Lord: {timing_data['vara_lord']} · Local Noon: {timing_data['solar_noon']} ({timing_data['timezone_label']}) · "
                f"Supportive Grahas: {', '.join(benefic_lords[:3])}"
            ),
            "prediction": (
                f"Today's strongest calculated windows at {birth_meta.get('location_name')} ({timing_data['timezone_label']}) are "
                f"{', '.join(w['label'] + ' (' + w['window'] + ')' for w in timing_data['windows'])}. "
                f"Benefic Gochara support currently comes from "
                + (", ".join(benefic_transits[:3]) if benefic_transits else f"your natal {h9['lord_name']}–{lagna['lord']} alignment")
                + ". "
                + (f"Active transit Drishti highlights: {'; '.join(active_drishti[:2])}. " if active_drishti else "")
                + f"Favorable days of the week for your chart are {', '.join(favorable_days)}, and harmonious hues include {', '.join(favorable_colors[:2])}."
            ),
        },
        {
            "key": "personal_overview",
            "title": "Personal Chart & Dasha Foundation",
            "basis": f"Lagna: {lagna['sanskrit_sign']} · Janma Rashi: {rashi['sanskrit_sign']} · Nakshatra: {rashi['nakshatra']} (Pada {rashi['pada']}) · Dasha: {md_lord}–{ad_lord}",
            "prediction": (
                f"Born under {lagna['sanskrit_sign']} Lagna ({lagna['degree']}°{lagna['arcminute']:02d}' in {lagna['nakshatra']} Pada {lagna['pada']}) "
                f"and {rashi['sanskrit_sign']} Janma Rashi, your Moon in {rashi['nakshatra']} (Pada {rashi['pada']}, ruled by {rashi['nakshatra_lord']}) "
                f"expresses {nak_qual} through a {pada_qual}. "
                f"You are currently in {md_lord} Mahadasha ({dasha['mahadasha_start']} to {dasha['mahadasha_end']}, placed in {md_house_txt}) "
                f"and {ad_lord} Antardasha ({dasha['antardasha_start']} to {dasha['antardasha_end']}, placed in {ad_house_txt}), "
                f"making {HOUSE_MEANINGS[md_planet['house']] if md_planet else 'long-term purpose'} and {HOUSE_MEANINGS[ad_planet['house']] if ad_planet else 'daily priorities'} central themes."
            ),
        },
        {
            "key": "marriage",
            "title": "Marriage & Partnerships",
            "basis": f"7th House: {h7['sign_label']} · Lord: {h7['lord_desc']} · D9 Lagna: {lagna.get('navamsa_sanskrit_sign', lagna.get('navamsa_sign', '—'))}",
            "prediction": (
                f"Your 7th house of committed alliance sits in {h7['sign_label']} ({h7['occupants_desc']}), led by {h7['lord_desc']} "
                f"in {_lord_house_nature(h7['lord_planet']['house'] if h7['lord_planet'] else None)}. "
                f"In your Navamsa (D9) chart, D9 Lagna rises in {lagna.get('navamsa_sanskrit_sign', lagna.get('navamsa_sign', '—'))} "
                f"with Venus in {h7['key_planet']['navamsa_sanskrit_sign'] if h7['key_planet'] else '—'}. "
                f"With transit Jupiter in House {jup_h} from Lagna (House {jup_moon_h} from Moon), shared respect and long-term goals clarify through honest dialogue."
            ),
        },
        {
            "key": "family",
            "title": "Family & Domestic Life",
            "basis": f"4th House: {h4['sign_label']} · Lord: {h4['lord_desc']} · Moon in {rashi['rashi_short']} (House {rashi['house']})",
            "prediction": (
                f"Your 4th house of home, roots, and emotional foundation lies in {h4['sign_label']} ({h4['occupants_desc']}), ruled by {h4['lord_desc']}. "
                f"With your natal Moon in House {rashi['house']} and transit Rashi lord {rashi_lord} in House {rashi_lord_transit_h} ({rashi_lord_live['rashi_short']}), "
                f"creating calm spaces at home and tending practical family logistics strengthens your overall equilibrium during {md_lord}–{ad_lord}."
            ),
        },
        {
            "key": "education",
            "title": "Education & Learning",
            "basis": f"4th House ({h4['sign_label']}), 5th House ({h5['sign_label']}), 9th House ({h9['sign_label']}) · Mercury & Jupiter",
            "prediction": (
                f"Learning style combines 4th house {h4['sign_label']}, 5th house {h5['sign_label']}, and 9th house {h9['sign_label']} (lord {h9['lord_desc']}), "
                f"supported by natal Mercury in House {h11['key_planet']['house'] if h11['key_planet'] else '—'} ({h11['key_planet']['rashi_short'] if h11['key_planet'] else '—'}) "
                f"and Jupiter in House {h2['key_planet']['house'] if h2['key_planet'] else '—'}. "
                f"Today's Mercury transit in House {mer_h} and Jupiter in House {jup_h} favor focused study, documentation, and mentorship."
            ),
        },
    ]

    return {
        "status": "calculated",
        "profile_complete": True,
        "calculated_at_utc": now_utc.replace(microsecond=0).isoformat(),
        "calculated_date_local": today_local.isoformat(),
        "system": "Individual Birth-Chart Personal Horoscope (Lahiri Chitrapaksha Ayanamsa + NASA JPL DE421)",
        "profile_summary": {
            "birth_profile_id": birth_meta.get("birth_profile_id"),
            "full_name": birth_meta.get("full_name") or birth_meta.get("label") or "Personal Chart",
            "birth_date": birth_meta.get("birth_date"),
            "birth_time": birth_meta.get("birth_time"),
            "location_name": birth_meta.get("location_name"),
            "gender": gender_val,
            "latitude": birth_meta.get("latitude"),
            "longitude": birth_meta.get("longitude"),
            "timezone": birth_meta.get("timezone"),
            "utc_offset_label": birth_meta.get("utc_offset_label"),
            "lagna": lagna["sanskrit_sign"],
            "lagna_detail": f"{lagna['degree']}°{lagna['arcminute']:02d}' · {lagna['nakshatra']} (Pada {lagna['pada']}) · Lord: {lagna['lord']}",
            "rashi": rashi["sanskrit_sign"],
            "rashi_detail": f"{rashi['degree']}°{rashi['arcminute']:02d}' · Lord: {rashi_lord} · Navamsa: {rashi.get('navamsa_sign', '—')}",
            "nakshatra": f"{rashi['nakshatra']} (Pada {rashi['pada']})",
            "nakshatra_name": rashi["nakshatra"],
            "nakshatra_pada": rashi["pada"],
            "nakshatra_lord": rashi["nakshatra_lord"],
            "ayanamsa": vedic.get("ayanamsa_label"),
            "current_dasha": dasha,
            "tara_bala": tara_bala,
            "chandra_bala": chandra_bala,
        },
        "live_sky": {
            "timestamp_utc": live_snap["timestamp_utc"],
            "ayanamsa": live_snap["ayanamsa"],
            "lunar": live_sky.get("lunar"),
            "retrograde_planets": live_sky.get("retrograde_planets") or [],
        },
        "current_planetary_positions": current_planetary_positions,
        "natal_planetary_positions": [
            {
                "name": np["name"],
                "vedic_name": np["vedic_name"],
                "sidereal_sign": np["sanskrit_sign"],
                "rashi_short": np["rashi_short"],
                "degree": np["degree"],
                "arcminute": np["arcminute"],
                "house": np.get("house"),
                "nakshatra": np["nakshatra"],
                "pada": np["pada"],
                "navamsa_sign": np.get("navamsa_sign"),
                "retrograde": np["retrograde"],
            }
            for np in natal_planets
        ],
        "favorable_influences": {
            **timing_data,
            "benefic_transits": benefic_transits,
            "caution_transits": caution_transits,
            "active_drishti": active_drishti[:6],
            "favorable_grahas": benefic_lords,
            "favorable_days": favorable_days,
            "favorable_colors": favorable_colors,
        },
        "sections": sections,
        "disclaimer": vedic.get("disclaimer"),
    }


def generate_individual_2027_predictions(chart_data: dict, birth_meta: dict) -> dict:
    """Generate personalized 2027 yearly + 12-month predictions from individual chart + 2027 transits + Dasha."""
    vedic = chart_data.get("vedic") or {}
    lagna = vedic.get("lagna") or {}
    rashi = vedic.get("rashi") or {}
    if not lagna or not rashi:
        return {"status": "unavailable", "reason": "Vedic Lagna and Janma Rashi are required for 2027 predictions."}

    transits_2027 = compute_2027_transits()
    if transits_2027.get("status") != "calculated":
        return {"status": "unavailable", "reason": transits_2027.get("reason", "2027 ephemeris unavailable")}

    lagna_idx = lagna["sign_index"]
    moon_idx = rashi["sign_index"]
    mahadashas = vedic.get("mahadasha") or []
    natal_planets = vedic.get("planets") or []

    jan_dasha = dasha_on_date(mahadashas, date(2027, 1, 15))
    jul_dasha = dasha_on_date(mahadashas, date(2027, 7, 15))
    dec_dasha = dasha_on_date(mahadashas, date(2027, 12, 15))

    # Track 2027 Dasha transitions
    dasha_shifts = []
    prev_pair = None
    for m in range(1, 13):
        d = dasha_on_date(mahadashas, date(2027, m, 15))
        pair = f"{d['mahadasha']}–{d['antardasha']}"
        if prev_pair and pair != prev_pair:
            dasha_shifts.append(f"Month {m}/2027 shifts into {pair} Dasha")
        prev_pair = pair

    m_jan = transits_2027["months"][0]["planets"]
    m_jul = transits_2027["months"][6]["planets"]
    jup_jan_h = _transit_house(m_jan["Jupiter"]["sign_index"], lagna_idx)
    jup_jul_h = _transit_house(m_jul["Jupiter"]["sign_index"], lagna_idx)
    sat_h = _transit_house(m_jul["Saturn"]["sign_index"], lagna_idx)
    rahu_h = _transit_house(m_jul["Rahu"]["sign_index"], lagna_idx)
    ketu_h = _transit_house(m_jul["Ketu"]["sign_index"], lagna_idx)

    h1 = _describe_house_basis(vedic, 1, "Sun")
    h2 = _describe_house_basis(vedic, 2, "Jupiter")
    h4 = _describe_house_basis(vedic, 4, "Moon")
    h5 = _describe_house_basis(vedic, 5, "Venus")
    h6 = _describe_house_basis(vedic, 6, "Saturn")
    h7 = _describe_house_basis(vedic, 7, "Venus")
    h10 = _describe_house_basis(vedic, 10, "Saturn")
    h11 = _describe_house_basis(vedic, 11, "Mercury")

    overview_2027 = (
        f"For your {lagna['sanskrit_sign']} Lagna and {rashi['sanskrit_sign']} Janma Rashi ({rashi['nakshatra']} Pada {rashi['pada']}), "
        f"2027 opens under {jan_dasha['mahadasha']} Mahadasha / {jan_dasha['antardasha']} Antardasha and closes in {dec_dasha['mahadasha']}–{dec_dasha['antardasha']}. "
        f"Transit Saturn moves through {m_jul['Saturn']['sidereal_sign']} (your House {sat_h} from Lagna, governing {HOUSE_MEANINGS[sat_h]}), "
        f"while Jupiter shifts between House {jup_jan_h} ({m_jan['Jupiter']['rashi_short']}) and House {jup_jul_h} ({m_jul['Jupiter']['rashi_short']}), "
        f"and the Rahu–Ketu nodal axis activates House {rahu_h} ({m_jul['Rahu']['rashi_short']}) and House {ketu_h} ({m_jul['Ketu']['rashi_short']}). "
        + (f"Key Dasha transition in 2027: {'; '.join(dasha_shifts)}." if dasha_shifts else f"Your {jul_dasha['mahadasha']}–{jul_dasha['antardasha']} cycle keeps a steady thematic thread throughout 2027.")
    )

    categories = [
        {
            "key": "love",
            "title": "Love Predictions (2027)",
            "basis": f"Natal 5th House ({h5['sign_label']}), Venus in House {h5['key_planet']['house'] if h5['key_planet'] else '—'}, 2027 Jupiter in H{jup_jul_h}",
            "prediction": (
                f"With your natal 5th house in {h5['sign_label']} (lord {h5['lord_desc']}) and Venus in House {h5['key_planet']['house'] if h5['key_planet'] else '—'}, "
                f"2027 brings emotional depth shaped by {jul_dasha['mahadasha']}–{jul_dasha['antardasha']} Dasha. Jupiter's transit through House {jup_jul_h} "
                f"casts benefic Drishti onto houses {_vedic_transit_aspects('Jupiter', jup_jul_h)}, encouraging sincere warmth in mid-year while Saturn in House {sat_h} asks for emotional maturity."
            ),
        },
        {
            "key": "marriage",
            "title": "Marriage Predictions (2027)",
            "basis": f"Natal 7th House ({h7['sign_label']}), Lord {h7['lord_name']}, D9 Lagna {lagna.get('navamsa_sign', '—')}, 2027 Saturn in H{sat_h}",
            "prediction": (
                f"Your 7th house {h7['sign_label']} ({h7['occupants_desc']}) and 7th lord {h7['lord_desc']} interact with 2027 Saturn in House {sat_h} and Rahu/Ketu across Houses {rahu_h}/{ketu_h}. "
                f"Married partners benefit from shared long-term planning and transparent boundaries; those seeking marriage find stronger alignment during months when Venus and Jupiter aspect your 1st or 7th houses."
            ),
        },
        {
            "key": "career",
            "title": "Career Predictions (2027)",
            "basis": f"Natal 10th House ({h10['sign_label']}), Lord {h10['lord_name']}, 2027 Saturn in H{sat_h} & Jupiter in H{jup_jul_h}",
            "prediction": (
                f"Your 10th house in {h10['sign_label']} (lord {h10['lord_desc']}) receives major 2027 structuring from Saturn in House {sat_h} ({m_jul['Saturn']['rashi_short']}). "
                f"Expect measurable progress through accountability, skill consolidation, and leadership in {jul_dasha['antardasha']} Antardasha. "
                f"Jupiter in House {jup_jul_h} highlights mentorship and recognition when you deliver consistent results."
            ),
        },
        {
            "key": "business",
            "title": "Business Predictions (2027)",
            "basis": f"Natal 7th/11th Houses, Mercury in House {h11['key_planet']['house'] if h11['key_planet'] else '—'}, Rahu in H{rahu_h}",
            "prediction": (
                f"With Rahu transiting House {rahu_h} ({m_jul['Rahu']['rashi_short']}) and Ketu in House {ketu_h}, 2027 rewards strategic partnerships rooted in your 7th lord {h7['lord_name']} and Mercury in House {h11['key_planet']['house'] if h11['key_planet'] else '—'}. "
                f"Expand digital or cross-region collaborations carefully during Q2–Q3 while avoiding speculative over-extension."
            ),
        },
        {
            "key": "finance",
            "title": "Finance Predictions (2027)",
            "basis": f"Natal 2nd House ({h2['sign_label']}), 11th House ({h11['sign_label']}), 2027 Jupiter in H{jup_jul_h}",
            "prediction": (
                f"Financial flow in 2027 reflects your 2nd house {h2['sign_label']} (lord {h2['lord_desc']}) and 11th house {h11['sign_label']}. "
                f"Jupiter's shift between House {jup_jan_h} and House {jup_jul_h} opens constructive wealth opportunities if paired with disciplined reserves—especially during {jul_dasha['mahadasha']}–{jul_dasha['antardasha']}."
            ),
        },
        {
            "key": "family",
            "title": "Family Predictions (2027)",
            "basis": f"Natal 4th House ({h4['sign_label']}), Moon in House {rashi['house']} ({rashi['rashi_short']})",
            "prediction": (
                f"Domestic themes center on your 4th house {h4['sign_label']} (lord {h4['lord_desc']}) and Moon in {rashi['sanskrit_sign']}. "
                f"With Ketu in House {ketu_h} and Jupiter moving into House {jup_jul_h}, 2027 favors resolving lingering property or family responsibilities through calm dialogue."
            ),
        },
        {
            "key": "health",
            "title": "Health Predictions (2027)",
            "basis": f"Lagna {lagna['rashi_short']} (Lord {h1['lord_name']}), 6th House ({h6['sign_label']}), Saturn in H{sat_h}",
            "prediction": (
                f"Vitality in 2027 depends on honoring your {lagna['rashi_short']} Lagna rhythm and 6th house {h6['sign_label']} ({h6['occupants_desc']}). "
                f"Saturn in House {sat_h} emphasizes joint care, restorative sleep, and stress management during Mars and Sun transit peaks."
            ),
        },
        {
            "key": "education",
            "title": "Education Predictions (2027)",
            "basis": f"4th/5th Houses, Jupiter in House {h2['key_planet']['house'] if h2['key_planet'] else '—'}, 2027 Jupiter in H{jup_jul_h}",
            "prediction": (
                f"Academic and skill growth in 2027 is driven by your 4th lord {h4['lord_name']}, 5th lord {h5['lord_name']}, and Jupiter transiting House {jup_jul_h}. "
                f"Structured certifications, research, and competitive preparation gain traction particularly from March through October 2027."
            ),
        },
    ]

    monthly_predictions = []
    for m_data in transits_2027["months"]:
        m_num = m_data["month"]
        m_dasha = dasha_on_date(mahadashas, date(2027, m_num, 15))
        p_map = m_data["planets"]

        transit_houses = {}
        key_transits_list = []
        aspects_triggered = []

        for pname in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
            tp = p_map[pname]
            th_lagna = _transit_house(tp["sign_index"], lagna_idx)
            th_moon = _transit_house(tp["sign_index"], moon_idx)
            transit_houses[pname] = th_lagna
            key_transits_list.append(
                {
                    "planet": pname,
                    "rashi": tp["sidereal_sign"],
                    "rashi_short": tp["rashi_short"],
                    "degree": tp["degree"],
                    "nakshatra": tp["nakshatra"],
                    "retrograde": tp["retrograde"],
                    "house_from_lagna": th_lagna,
                    "house_from_moon": th_moon,
                }
            )
            if pname in ("Jupiter", "Saturn", "Mars") and th_lagna is not None:
                drishti_houses = _vedic_transit_aspects(pname, th_lagna)
                touched = [
                    np["name"]
                    for np in natal_planets
                    if np.get("house") in drishti_houses
                ]
                if touched:
                    aspects_triggered.append(
                        f"Transit {pname} in House {th_lagna} ({tp['rashi_short']}) aspects natal {', '.join(touched)}"
                    )

        sun_h = transit_houses["Sun"]
        mars_h = transit_houses["Mars"]
        ven_h = transit_houses["Venus"]
        mer_h = transit_houses["Mercury"]
        jup_h = transit_houses["Jupiter"]
        sat_mh = transit_houses["Saturn"]

        retro_notes = [
            f"{pname} (R)"
            for pname in ("Mercury", "Venus", "Mars", "Jupiter", "Saturn")
            if p_map[pname]["retrograde"]
        ]
        retro_str = f" Retrograde motion in {', '.join(retro_notes)} invites careful review." if retro_notes else ""

        summary = (
            f"In {m_data['label']}, you run {m_dasha['mahadasha']} Mahadasha / {m_dasha['antardasha']} Antardasha. "
            f"Transit Sun illuminates your House {sun_h} ({p_map['Sun']['rashi_short']}, {HOUSE_MEANINGS[sun_h]}), "
            f"Jupiter occupies House {jup_h} ({p_map['Jupiter']['rashi_short']}), and Saturn steadies House {sat_mh} ({p_map['Saturn']['rashi_short']}). "
            f"Mars in House {mars_h} energizes initiative while Venus in House {ven_h} and Mercury in House {mer_h} guide relationships and agreements.{retro_str}"
        )

        monthly_predictions.append(
            {
                "month": m_num,
                "month_name": m_data["month_name"],
                "label": m_data["label"],
                "active_dasha": m_dasha,
                "key_transits": key_transits_list,
                "aspects_triggered": aspects_triggered[:5],
                "summary": summary,
                "career_finance": (
                    f"Sun in House {sun_h} and Mercury in House {mer_h} spotlight {HOUSE_MEANINGS[sun_h]}; "
                    f"with Saturn in House {sat_mh}, steady discipline supports work and finances under {m_dasha['antardasha']} Antardasha."
                ),
                "love_family": (
                    f"Venus in House {ven_h} ({p_map['Venus']['rashi_short']}) shapes warmth and partnership harmony, "
                    f"while Moon in {p_map['Moon']['rashi_short']} (House {transit_houses['Moon']}) highlights family dialogue."
                ),
                "health_guidance": (
                    f"Mars in House {mars_h} boosts drive—channel energy into structured routines and rest to counterbalance Saturn in House {sat_mh}."
                ),
            }
        )

    return {
        "status": "calculated",
        "system": "2027 Individual Future Predictions (Birth Chart + Lahiri Ayanamsa + 2027 Transits + Mahadasha/Antardasha)",
        "profile_summary": {
            "full_name": birth_meta.get("full_name") or birth_meta.get("label") or "Personal Chart",
            "birth_date": birth_meta.get("birth_date"),
            "birth_time": birth_meta.get("birth_time"),
            "location_name": birth_meta.get("location_name"),
            "latitude": birth_meta.get("latitude"),
            "longitude": birth_meta.get("longitude"),
            "timezone": birth_meta.get("timezone"),
            "utc_offset_label": birth_meta.get("utc_offset_label"),
            "lagna": lagna["sanskrit_sign"],
            "rashi": rashi["sanskrit_sign"],
            "nakshatra": f"{rashi['nakshatra']} (Pada {rashi['pada']})",
            "ayanamsa": vedic.get("ayanamsa_label"),
            "dasha_2027_start": jan_dasha,
            "dasha_2027_mid": jul_dasha,
            "dasha_2027_end": dec_dasha,
        },
        "overview_2027": overview_2027,
        "categories": categories,
        "monthly_predictions": monthly_predictions,
        "disclaimer": vedic.get("disclaimer"),
    }


def generate_rashi_2027_predictions(rashi_slug: str | None = None) -> dict:
    """Generate Moon-sign forecasts from DE421/Lahiri whole-sign transit houses."""
    transits_2027 = compute_2027_transits()
    if transits_2027.get("status") != "calculated":
        return {"status": "unavailable", "reason": transits_2027.get("reason", "2027 ephemeris unavailable")}

    targets = RASHI_META
    if rashi_slug:
        cleaned = rashi_slug.strip().lower()
        targets = [r for r in RASHI_META if r["slug"] == cleaned or r["english"].lower() == cleaned]
        if not targets:
            return {"status": "not_found", "reason": "Rashi not found."}

    month_data = transits_2027["months"]
    m_jan, m_jul, m_dec = (month_data[index]["planets"] for index in (0, 6, 11))
    results = []
    for meta in targets:
        r_idx = meta["number"] - 1
        house = lambda month, planet: _transit_house(month[planet]["sign_index"], r_idx)
        jup_jan_h, jup_jul_h, jup_dec_h = house(m_jan, "Jupiter"), house(m_jul, "Jupiter"), house(m_dec, "Jupiter")
        sat_jan_h, sat_jul_h, sat_dec_h = house(m_jan, "Saturn"), house(m_jul, "Saturn"), house(m_dec, "Saturn")
        rahu_h, ketu_h = house(m_jul, "Rahu"), house(m_jul, "Ketu")
        jup_tone = GOCHARA_GUIDANCE["Jupiter"]["good"] if jup_jul_h in GOCHARA_GUIDANCE["Jupiter"]["favorable"] else GOCHARA_GUIDANCE["Jupiter"]["mixed"]
        sat_tone = GOCHARA_GUIDANCE["Saturn"]["good"] if sat_jul_h in GOCHARA_GUIDANCE["Saturn"]["favorable"] else GOCHARA_GUIDANCE["Saturn"]["mixed"]

        overall_2027 = (
            f"For {meta['label']}, the 2027 forecast uses whole-sign houses counted from the Moon sign. At January, July, and December checkpoints, "
            f"Jupiter occupies houses {jup_jan_h}, {jup_jul_h}, and {jup_dec_h} "
            f"({m_jan['Jupiter']['rashi_short']} ? {m_jul['Jupiter']['rashi_short']} ? {m_dec['Jupiter']['rashi_short']}); its July placement {jup_tone}. "
            f"Saturn occupies houses {sat_jan_h}, {sat_jul_h}, and {sat_dec_h}; its July placement {sat_tone}. "
            f"At the July checkpoint Rahu is in house {rahu_h} and Ketu in house {ketu_h}, emphasizing {HOUSE_MEANINGS[rahu_h]} and {HOUSE_MEANINGS[ketu_h]} respectively."
        )
        categories = {
            key: _category_forecast(key, meta["sanskrit"], m_jan, m_jul, m_dec, r_idx)
            for key in ("love", "marriage", "career", "business", "finance", "family", "health", "education")
        }

        monthly = []
        for m_data in month_data:
            pm = m_data["planets"]
            houses = {name: house(pm, name) for name in ("Sun", "Moon", "Mars", "Mercury", "Venus", "Jupiter", "Saturn", "Rahu", "Ketu")}
            clauses = {name: _planet_month_clause(name, pm[name], houses[name]) for name in houses}
            retro = [name for name in ("Mercury", "Venus", "Mars", "Jupiter", "Saturn") if pm[name]["retrograde"]]
            retro_note = f" · Retrograde at this checkpoint: {', '.join(retro)}" if retro else ""
            transit_changes = [
                f"{event['planet']} entered {event['to_rashi']} from {event['from_rashi']} at {event['at_utc']}"
                for event in m_data.get("ingresses", [])
            ]
            transit_summary = (
                f"DE421/Lahiri positions sampled {m_data['reference_utc']} | "
                + " | ".join(f"{name}: {pm[name]['rashi_short']} (house {houses[name]})" for name in houses)
                + retro_note
            )
            prediction = _monthly_prediction_text(meta, m_data, pm, houses, clauses, retro)
            advice = (
                f"For {meta['sanskrit']} in {m_data['month_name']}, {HOUSE_ACTIONS[houses['Sun']].lower().rstrip('.')}. "
                f"In this {meta['sanskrit']} {m_data['month_name']} forecast, Jupiter's house {houses['Jupiter']} placement "
                f"{'supports measured expansion' if houses['Jupiter'] in GOCHARA_GUIDANCE['Jupiter']['favorable'] else 'calls for patient expectations'}; "
                f"Saturn in house {houses['Saturn']} rewards consistency over shortcuts."
            )
            prediction = _scope_monthly_sentences(prediction, meta["sanskrit"], m_data["month_name"])
            advice = _scope_monthly_sentences(advice, meta["sanskrit"], m_data["month_name"])
            monthly.append({
                "month": m_data["month"], "month_name": m_data["month_name"], "label": m_data["label"],
                "reference_utc": m_data["reference_utc"], "transit_summary": transit_summary,
                "prediction": prediction, "advice": advice, "transit_changes": transit_changes,
            })

        results.append({
            "rashi": meta, "overall_2027": overall_2027,
            "transit_highlights": {
                "jupiter": f"H{jup_jan_h} ({m_jan['Jupiter']['rashi_short']}) ? H{jup_jul_h} ({m_jul['Jupiter']['rashi_short']}) ? H{jup_dec_h} ({m_dec['Jupiter']['rashi_short']})",
                "saturn": f"H{sat_jan_h} ? H{sat_jul_h} ? H{sat_dec_h} ({m_jul['Saturn']['rashi_short']} at July checkpoint)",
                "rahu_ketu": f"Rahu H{rahu_h} ({m_jul['Rahu']['rashi_short']}) / Ketu H{ketu_h} ({m_jul['Ketu']['rashi_short']}) at July checkpoint",
            },
            "categories": categories, "monthly_predictions": monthly,
        })

    return {
        "status": "calculated",
        "system": "2027 General Rashi Predictions (12 Rashis ? Sidereal Gochara via JPL DE421)",
        "year": 2027, "ephemeris": transits_2027["ephemeris"],
        "ayanamsa_system": transits_2027["ayanamsa_system"],
        "node_model": "Meeus mean ascending lunar node; Ketu exactly opposite Rahu",
        "rashis": results if not rashi_slug else results[0],
        "disclaimer": "These are general Moon-sign transit interpretations, not individual certainty or health diagnosis. For a birth-chart-specific reading, use Personal Horoscope.",
    }
