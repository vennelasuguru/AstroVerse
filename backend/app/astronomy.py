"""Astronomical engine powered by JPL DE421 via Skyfield.

Computes tropical natal positions, Lahiri (Chitrapaksha) sidereal Kundli positions,
Navamsa (D9), Vimshottari Mahadasha & Antardasha, and 2027 sidereal transits.
"""

import logging
import math
from copy import deepcopy
from datetime import date, datetime, time, timedelta, timezone

from app.config import settings

logger = logging.getLogger("astroverse.astronomy")

SIGN_NAMES = [
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorpio",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
]

VEDIC_SIGNS = [
    "Mesha (Aries)",
    "Vrishabha (Taurus)",
    "Mithuna (Gemini)",
    "Karka (Cancer)",
    "Simha (Leo)",
    "Kanya (Virgo)",
    "Tula (Libra)",
    "Vrischika (Scorpio)",
    "Dhanu (Sagittarius)",
    "Makara (Capricorn)",
    "Kumbha (Aquarius)",
    "Meena (Pisces)",
]

RASHI_SHORT = [
    "Mesha",
    "Vrishabha",
    "Mithuna",
    "Karka",
    "Simha",
    "Kanya",
    "Tula",
    "Vrischika",
    "Dhanu",
    "Makara",
    "Kumbha",
    "Meena",
]

RASHI_SLUGS = [
    "mesha",
    "vrishabha",
    "mithuna",
    "karka",
    "simha",
    "kanya",
    "tula",
    "vrischika",
    "dhanu",
    "makara",
    "kumbha",
    "meena",
]

RASHI_LORDS = [
    "Mars",
    "Venus",
    "Mercury",
    "Moon",
    "Sun",
    "Mercury",
    "Venus",
    "Mars",
    "Jupiter",
    "Saturn",
    "Saturn",
    "Jupiter",
]

NAKSHATRAS = [
    ("Ashwini", "Ketu"),
    ("Bharani", "Venus"),
    ("Krittika", "Sun"),
    ("Rohini", "Moon"),
    ("Mrigashira", "Mars"),
    ("Ardra", "Rahu"),
    ("Punarvasu", "Jupiter"),
    ("Pushya", "Saturn"),
    ("Ashlesha", "Mercury"),
    ("Magha", "Ketu"),
    ("Purva Phalguni", "Venus"),
    ("Uttara Phalguni", "Sun"),
    ("Hasta", "Moon"),
    ("Chitra", "Mars"),
    ("Swati", "Rahu"),
    ("Vishakha", "Jupiter"),
    ("Anuradha", "Saturn"),
    ("Jyeshtha", "Mercury"),
    ("Mula", "Ketu"),
    ("Purva Ashadha", "Venus"),
    ("Uttara Ashadha", "Sun"),
    ("Shravana", "Moon"),
    ("Dhanishta", "Mars"),
    ("Shatabhisha", "Rahu"),
    ("Purva Bhadrapada", "Jupiter"),
    ("Uttara Bhadrapada", "Saturn"),
    ("Revati", "Mercury"),
]

VEDIC_PLANET_NAMES = {
    "Sun": "Surya (Sun)",
    "Moon": "Chandra (Moon)",
    "Mars": "Mangala (Mars)",
    "Mercury": "Budha (Mercury)",
    "Jupiter": "Guru (Jupiter)",
    "Venus": "Shukra (Venus)",
    "Saturn": "Shani (Saturn)",
}

VIMSHOTTARI_ORDER = [
    ("Ketu", 7),
    ("Venus", 20),
    ("Sun", 6),
    ("Moon", 10),
    ("Mars", 7),
    ("Rahu", 18),
    ("Jupiter", 16),
    ("Saturn", 19),
    ("Mercury", 17),
]

ASPECT_DEFS = [
    ("Conjunction", 0.0, 8.0, "Focused blend"),
    ("Sextile", 60.0, 5.0, "Supportive flow"),
    ("Square", 90.0, 6.0, "Dynamic tension"),
    ("Trine", 120.0, 6.0, "Natural harmony"),
    ("Opposition", 180.0, 8.0, "Polarized awareness"),
]

# DE421 body names. Outer planets are barycenters in this kernel.
PLANET_BODIES = [
    ("Sun", "sun", "body center"),
    ("Moon", "moon", "body center"),
    ("Mercury", "mercury", "body center"),
    ("Venus", "venus", "body center"),
    ("Mars", "mars", "body center"),
    ("Jupiter", "jupiter barycenter", "planetary barycenter"),
    ("Saturn", "saturn barycenter", "planetary barycenter"),
    ("Uranus", "uranus barycenter", "planetary barycenter"),
    ("Neptune", "neptune barycenter", "planetary barycenter"),
    ("Pluto", "pluto barycenter", "planetary barycenter"),
]

EPHEMERIS_START = date(1900, 1, 1)
EPHEMERIS_END = date(2050, 12, 31)

_state = {"loaded": False, "eph": None, "ts": None, "error": None}
_transits_2027_cache: dict | None = None


def load_ephemeris():
    if _state["loaded"]:
        return _state["eph"], _state["ts"], _state["error"]
    _state["loaded"] = True
    try:
        from skyfield.api import Loader

        settings.ephemeris_dir.mkdir(parents=True, exist_ok=True)
        loader = Loader(str(settings.ephemeris_dir))
        _state["eph"] = loader("de421.bsp")
        _state["ts"] = loader.timescale()
    except Exception:
        logger.exception("JPL DE421 ephemeris failed to load")
        _state["error"] = (
            "The JPL DE421 ephemeris could not be loaded, so planetary positions were not calculated."
        )
    return _state["eph"], _state["ts"], _state["error"]


def ephemeris_status() -> str:
    _eph, _ts, error = load_ephemeris()
    return "unavailable" if error else "ready"


def _sign_parts(longitude: float) -> dict:
    longitude = longitude % 360
    sign_index = int(longitude // 30) % 12
    within = longitude % 30
    degrees = int(within)
    # Truncate minutes so rounding cannot move a body into the next sign early.
    minutes = int((within - degrees) * 60)
    return {
        "longitude": round(longitude, 6),
        "sign": SIGN_NAMES[sign_index],
        "sign_index": sign_index,
        "degree": degrees,
        "arcminute": minutes,
        "label": f"{degrees}° {minutes:02d}' {SIGN_NAMES[sign_index]}",
    }


def _true_obliquity_radians(t) -> float:
    from skyfield.nutationlib import iau2000b, mean_obliquity

    _dpsi, deps = iau2000b(t.tt)
    return mean_obliquity(t.tt) + deps


def _ascendant_and_midheaven(t, latitude: float, longitude: float) -> tuple[float, float]:
    """Tropical ascendant and midheaven from apparent sidereal time and true obliquity."""
    eps = _true_obliquity_radians(t)
    ramc = math.radians((t.gast * 15.0 + longitude) % 360.0)
    lat = math.radians(latitude)
    midheaven = math.degrees(math.atan2(math.sin(ramc), math.cos(ramc) * math.cos(eps))) % 360.0
    ascendant = math.degrees(
        math.atan2(
            math.cos(ramc),
            -(math.sin(ramc) * math.cos(eps) + math.tan(lat) * math.sin(eps)),
        )
    ) % 360.0
    return ascendant, midheaven


def _mean_lunar_node(jd_tt: float) -> float:
    """Mean ascending node from Meeus, Astronomical Algorithms. Not the osculating node."""
    t = (jd_tt - 2451545.0) / 36525.0
    omega = 125.0445479 - 1934.1362891 * t + 0.0020754 * t * t + (t * t * t) / 467441.0
    return omega % 360.0


def _lahiri_ayanamsa(jd_tt: float) -> float:
    """Lahiri (Chitra Paksha) ayanamsa in degrees for epoch J2000 + precession."""
    t = (jd_tt - 2451545.0) / 36525.0
    return 23.857092 + (5029.0966 * t + 1.11113 * t * t) / 3600.0


def _nakshatra_parts(sidereal_lon: float) -> dict:
    lon = sidereal_lon % 360.0
    span = 360.0 / 27.0  # 13°20'
    idx = int(lon // span) % 27
    within = lon - idx * span
    pada = int(within // (span / 4.0)) + 1
    if pada > 4:
        pada = 4
    name, lord = NAKSHATRAS[idx]
    return {"nakshatra": name, "nakshatra_lord": lord, "pada": pada}


def _navamsa_parts(sidereal_lon: float) -> dict:
    lon = sidereal_lon % 360.0
    navamsa_index = int(lon // (360.0 / 108.0)) % 12
    return {
        "navamsa_sign": SIGN_NAMES[navamsa_index],
        "navamsa_sign_index": navamsa_index,
        "navamsa_sanskrit_sign": VEDIC_SIGNS[navamsa_index],
    }


def _vimshottari_mahadasha(moon_sidereal_lon: float, birth_utc: datetime) -> list[dict]:
    lon = moon_sidereal_lon % 360.0
    span = 360.0 / 27.0
    nak_idx = int(lon // span) % 27
    fraction_elapsed = (lon - nak_idx * span) / span
    fraction_remaining = max(0.0, 1.0 - fraction_elapsed)

    start_lord = NAKSHATRAS[nak_idx][1]
    start_idx = next(i for i, (lord, _yrs) in enumerate(VIMSHOTTARI_ORDER) if lord == start_lord)

    now_utc = datetime.now(timezone.utc)
    cursor = birth_utc
    periods = []
    for offset in range(9):
        lord, full_years = VIMSHOTTARI_ORDER[(start_idx + offset) % 9]
        duration_years = full_years * fraction_remaining if offset == 0 else float(full_years)
        end_dt = cursor + timedelta(days=duration_years * 365.2425)

        # Calculate exact Antardasha (Bhukti) sub-periods starting from theoretical Mahadasha start
        if offset == 0:
            theoretical_start = birth_utc - timedelta(days=(full_years * fraction_elapsed) * 365.2425)
        else:
            theoretical_start = cursor

        antardashas = []
        ad_cursor = theoretical_start
        for ad_offset in range(9):
            ad_lord, ad_full_years = VIMSHOTTARI_ORDER[(start_idx + offset + ad_offset) % 9]
            ad_years = (full_years * ad_full_years) / 120.0
            ad_end = ad_cursor + timedelta(days=ad_years * 365.2425)
            if ad_end > birth_utc:
                clipped_start = max(ad_cursor, birth_utc)
                antardashas.append(
                    {
                        "mahadasha_lord": lord,
                        "lord": ad_lord,
                        "years": round(ad_years, 2),
                        "start_date": clipped_start.date().isoformat(),
                        "end_date": ad_end.date().isoformat(),
                        "is_current": clipped_start <= now_utc < ad_end,
                    }
                )
            ad_cursor = ad_end

        periods.append(
            {
                "lord": lord,
                "years": round(duration_years, 2),
                "start_date": cursor.date().isoformat(),
                "end_date": end_dt.date().isoformat(),
                "is_current": cursor <= now_utc < end_dt,
                "antardasha": antardashas,
            }
        )
        cursor = end_dt
    return periods


def dasha_on_date(mahadasha_list: list[dict], target_date: date) -> dict:
    """Return the active Mahadasha and Antardasha on a given date."""
    iso = target_date.isoformat()
    for md in mahadasha_list or []:
        if md["start_date"] <= iso <= md["end_date"]:
            active_ad = None
            for ad in md.get("antardasha") or []:
                if ad["start_date"] <= iso <= ad["end_date"]:
                    active_ad = ad
                    break
            if active_ad is None and md.get("antardasha"):
                active_ad = md["antardasha"][-1]
            return {
                "mahadasha": md["lord"],
                "mahadasha_start": md["start_date"],
                "mahadasha_end": md["end_date"],
                "antardasha": active_ad["lord"] if active_ad else md["lord"],
                "antardasha_start": active_ad["start_date"] if active_ad else md["start_date"],
                "antardasha_end": active_ad["end_date"] if active_ad else md["end_date"],
            }
    if mahadasha_list:
        last = mahadasha_list[-1]
        return {
            "mahadasha": last["lord"],
            "mahadasha_start": last["start_date"],
            "mahadasha_end": last["end_date"],
            "antardasha": last["lord"],
            "antardasha_start": last["start_date"],
            "antardasha_end": last["end_date"],
        }
    return {
        "mahadasha": "Unknown",
        "mahadasha_start": "",
        "mahadasha_end": "",
        "antardasha": "Unknown",
        "antardasha_start": "",
        "antardasha_end": "",
    }


def _calculate_aspects(planets: list[dict]) -> list[dict]:
    aspects = []
    for i in range(len(planets)):
        for j in range(i + 1, len(planets)):
            p1, p2 = planets[i], planets[j]
            diff = abs(p1["longitude"] - p2["longitude"]) % 360.0
            if diff > 180.0:
                diff = 360.0 - diff
            for name, exact_angle, max_orb, nature in ASPECT_DEFS:
                orb = abs(diff - exact_angle)
                if orb <= max_orb:
                    aspects.append(
                        {
                            "planet_a": p1["name"],
                            "planet_b": p2["name"],
                            "aspect": name,
                            "angle": exact_angle,
                            "orb": round(orb, 2),
                            "nature": nature,
                        }
                    )
                    break
    return aspects


def _vedic_aspects(vedic_planets: list[dict]) -> list[dict]:
    """Calculate traditional Parashari Graha Drishti (aspects) between sidereal planets."""
    aspects = []
    special_houses = {
        "Mars": {4, 7, 8},
        "Jupiter": {5, 7, 9},
        "Saturn": {3, 7, 10},
        "Rahu": {5, 7, 9},
        "Ketu": {5, 7, 9},
    }
    for p1 in vedic_planets:
        s1 = p1.get("sign_index")
        if s1 is None:
            continue
        drishti_set = special_houses.get(p1["name"], {7})
        for p2 in vedic_planets:
            if p1["name"] == p2["name"]:
                continue
            s2 = p2.get("sign_index")
            if s2 is None:
                continue
            dist = ((s2 - s1) % 12) + 1
            if dist in drishti_set:
                aspects.append(
                    {
                        "from_planet": p1["name"],
                        "to_planet": p2["name"],
                        "aspect_house": dist,
                        "label": f"{p1['name']} casts {dist}th Drishti on {p2['name']}",
                    }
                )
    return aspects


def _body_longitude(eph, earth, body_name: str, t) -> float:
    from skyfield.framelib import ecliptic_frame

    apparent = earth.at(t).observe(eph[body_name]).apparent()
    _lat, lon, _distance = apparent.frame_latlon(ecliptic_frame)
    return float(lon.degrees) % 360.0


def _moved_backward(previous: float, current: float) -> bool:
    delta = (current - previous + 540.0) % 360.0 - 180.0
    return delta < 0


def _sidereal_transit_sign(moment: datetime, planet: str, eph, ts) -> int:
    """Return a planet's Lahiri sign from the same DE421 pipeline as snapshots."""
    t = ts.from_datetime(moment.astimezone(timezone.utc))
    if planet in {"Rahu", "Ketu"}:
        longitude = _mean_lunar_node(float(t.tt))
        if planet == "Ketu":
            longitude = (longitude + 180.0) % 360.0
    else:
        body_name = next(body for name, body, _kind in PLANET_BODIES if name == planet)
        longitude = _body_longitude(eph, eph["earth"], body_name, t)
    sidereal_longitude = (longitude - _lahiri_ayanamsa(float(t.tt))) % 360.0
    return int(sidereal_longitude // 30.0)


def _find_transit_ingress(planet: str, from_sign: int, low: datetime, high: datetime, eph, ts) -> datetime:
    """Bisect a daily sign change to the nearest second using DE421 positions."""
    while (high - low).total_seconds() > 1:
        midpoint = low + (high - low) / 2
        if _sidereal_transit_sign(midpoint, planet, eph, ts) == from_sign:
            low = midpoint
        else:
            high = midpoint
    return high.replace(microsecond=0)


def calculate_chart(moment: datetime, latitude: float, longitude: float) -> dict:
    if moment.tzinfo is None:
        raise ValueError("Chart time must be timezone-aware.")
    utc_moment = moment.astimezone(timezone.utc)
    birth_day = utc_moment.date()
    not_calculated = [
        {
            "item": "Placidus, Koch, and Regiomontanus cusps",
            "reason": "Vedic Kundli uses Whole-Sign (Rashi Bhava) from Sidereal Lagna; Western view uses equal houses from Tropical Ascendant.",
        },
        {
            "item": "Topocentric positions",
            "reason": "Planet longitudes are geocentric apparent positions, not parallax-adjusted for the birthplace surface.",
        },
        {
            "item": "Osculating lunar nodes",
            "reason": "Rahu and Ketu use the Meeus mean lunar node series rather than the osculating node.",
        },
    ]
    if not (EPHEMERIS_START <= birth_day <= EPHEMERIS_END):
        return {
            "status": "unavailable",
            "reason": "This date is outside the 1900–2050 range supported by the DE421 file used here. No positions were calculated.",
            "not_calculated": not_calculated,
        }

    eph, ts, error = load_ephemeris()
    if error:
        return {"status": "unavailable", "reason": error, "not_calculated": not_calculated}

    try:
        t = ts.from_datetime(utc_moment)
        t_prev = ts.from_datetime(utc_moment - timedelta(days=1))
        earth = eph["earth"]
        planets = []
        missing = []
        for name, body_name, kind in PLANET_BODIES:
            try:
                longitude_now = _body_longitude(eph, earth, body_name, t)
                longitude_prev = _body_longitude(eph, earth, body_name, t_prev)
            except Exception:
                logger.exception("Missing ephemeris body %s", body_name)
                missing.append(name)
                continue
            planets.append(
                {
                    "name": name,
                    "body": body_name,
                    "body_kind": kind,
                    "retrograde": _moved_backward(longitude_prev, longitude_now),
                    **_sign_parts(longitude_now),
                }
            )
        for name in missing:
            not_calculated.append(
                {"item": name, "reason": "This body was not available in the loaded JPL kernel."}
            )

        angles = []
        houses = []
        angle_note = None
        if abs(latitude) > 66.0:
            not_calculated.append(
                {
                    "item": "Ascendant, midheaven, and houses",
                    "reason": "House geometry is unreliable this close to the pole, so it was not calculated.",
                }
            )
            angle_note = "Ascendant and houses were skipped because the latitude is beyond 66 degrees."
        else:
            ascendant, midheaven = _ascendant_and_midheaven(t, latitude, longitude)
            angles = [
                {"name": "Ascendant", "system": "tropical, apparent sidereal time", **_sign_parts(ascendant)},
                {"name": "Midheaven", "system": "tropical, apparent sidereal time", **_sign_parts(midheaven)},
            ]
            for index in range(12):
                cusp = (ascendant + index * 30.0) % 360.0
                houses.append({"house": index + 1, "system": "equal houses", **_sign_parts(cusp)})

        mean_node = _mean_lunar_node(float(t.tt))
        nodes = [
            {
                "name": "Mean ascending node",
                "method": "Meeus mean lunar node",
                **_sign_parts(mean_node),
            },
            {
                "name": "Mean descending node",
                "method": "Opposite of the mean ascending node",
                **_sign_parts((mean_node + 180.0) % 360.0),
            },
        ]

        # Build Vedic Sidereal Kundli (Lahiri ayanamsa + whole-sign Bhava from Lagna)
        ayanamsa = _lahiri_ayanamsa(float(t.tt))
        aya_deg = int(ayanamsa)
        aya_min = int((ayanamsa - aya_deg) * 60)
        vedic_lagna = None
        lagna_sign_index = None
        navamsa_lagna_idx = None
        if abs(latitude) <= 66.0 and angles:
            sidereal_asc = (angles[0]["longitude"] - ayanamsa) % 360.0
            lagna_parts = _sign_parts(sidereal_asc)
            lagna_sign_index = lagna_parts["sign_index"]
            d9_lagna = _navamsa_parts(sidereal_asc)
            navamsa_lagna_idx = d9_lagna["navamsa_sign_index"]
            vedic_lagna = {
                **lagna_parts,
                "sanskrit_sign": VEDIC_SIGNS[lagna_sign_index],
                "rashi_short": RASHI_SHORT[lagna_sign_index],
                "lord": RASHI_LORDS[lagna_sign_index],
                **_nakshatra_parts(sidereal_asc),
                **d9_lagna,
            }

        vedic_planets = []
        for p in planets:
            if p["name"] not in VEDIC_PLANET_NAMES:
                continue
            sid_lon = (p["longitude"] - ayanamsa) % 360.0
            parts = _sign_parts(sid_lon)
            d9_parts = _navamsa_parts(sid_lon)
            house_num = (
                ((parts["sign_index"] - lagna_sign_index) % 12) + 1
                if lagna_sign_index is not None
                else None
            )
            d9_house = (
                ((d9_parts["navamsa_sign_index"] - navamsa_lagna_idx) % 12) + 1
                if navamsa_lagna_idx is not None
                else None
            )
            vedic_planets.append(
                {
                    "name": p["name"],
                    "vedic_name": VEDIC_PLANET_NAMES[p["name"]],
                    "retrograde": p["retrograde"],
                    "sanskrit_sign": VEDIC_SIGNS[parts["sign_index"]],
                    "rashi_short": RASHI_SHORT[parts["sign_index"]],
                    "sign_lord": RASHI_LORDS[parts["sign_index"]],
                    "house": house_num,
                    "navamsa_house": d9_house,
                    **d9_parts,
                    **_nakshatra_parts(sid_lon),
                    **parts,
                }
            )

        for node_name, vedic_label, trop_lon in [
            ("Rahu", "Rahu (Mean North Node)", mean_node),
            ("Ketu", "Ketu (Mean South Node)", (mean_node + 180.0) % 360.0),
        ]:
            sid_lon = (trop_lon - ayanamsa) % 360.0
            parts = _sign_parts(sid_lon)
            d9_parts = _navamsa_parts(sid_lon)
            house_num = (
                ((parts["sign_index"] - lagna_sign_index) % 12) + 1
                if lagna_sign_index is not None
                else None
            )
            d9_house = (
                ((d9_parts["navamsa_sign_index"] - navamsa_lagna_idx) % 12) + 1
                if navamsa_lagna_idx is not None
                else None
            )
            vedic_planets.append(
                {
                    "name": node_name,
                    "vedic_name": vedic_label,
                    "retrograde": True,
                    "sanskrit_sign": VEDIC_SIGNS[parts["sign_index"]],
                    "rashi_short": RASHI_SHORT[parts["sign_index"]],
                    "sign_lord": RASHI_LORDS[parts["sign_index"]],
                    "house": house_num,
                    "navamsa_house": d9_house,
                    **d9_parts,
                    **_nakshatra_parts(sid_lon),
                    **parts,
                }
            )

        vedic_houses = []
        navamsa_houses = []
        if lagna_sign_index is not None:
            for house_idx in range(1, 13):
                sign_idx = (lagna_sign_index + house_idx - 1) % 12
                occupants = [vp["name"] for vp in vedic_planets if vp["house"] == house_idx]
                vedic_houses.append(
                    {
                        "house": house_idx,
                        "sign": SIGN_NAMES[sign_idx],
                        "sign_index": sign_idx,
                        "sanskrit_sign": VEDIC_SIGNS[sign_idx],
                        "rashi_short": RASHI_SHORT[sign_idx],
                        "lord": RASHI_LORDS[sign_idx],
                        "planets": occupants,
                    }
                )
        if navamsa_lagna_idx is not None:
            for house_idx in range(1, 13):
                sign_idx = (navamsa_lagna_idx + house_idx - 1) % 12
                occupants = [vp["name"] for vp in vedic_planets if vp["navamsa_house"] == house_idx]
                navamsa_houses.append(
                    {
                        "house": house_idx,
                        "sign": SIGN_NAMES[sign_idx],
                        "sign_index": sign_idx,
                        "sanskrit_sign": VEDIC_SIGNS[sign_idx],
                        "rashi_short": RASHI_SHORT[sign_idx],
                        "lord": RASHI_LORDS[sign_idx],
                        "planets": occupants,
                    }
                )

        moon_vedic = next((vp for vp in vedic_planets if vp["name"] == "Moon"), None)
        sun_vedic = next((vp for vp in vedic_planets if vp["name"] == "Sun"), None)
        mahadasha = (
            _vimshottari_mahadasha(moon_vedic["longitude"], utc_moment)
            if moon_vedic is not None
            else []
        )
        current_dasha = dasha_on_date(mahadasha, datetime.now(timezone.utc).date()) if mahadasha else None
        dasha_2027_mid = dasha_on_date(mahadasha, date(2027, 7, 1)) if mahadasha else None
        aspects = _calculate_aspects(planets)
        vedic_aspects = _vedic_aspects(vedic_planets)
        vedic_summary = {
            "ayanamsa": round(ayanamsa, 4),
            "ayanamsa_label": f"Lahiri (Chitra Paksha) {aya_deg}° {aya_min:02d}'",
            "house_system": "Whole Sign (Rashi Bhava) from Sidereal Lagna",
            "lagna": vedic_lagna,
            "rashi": moon_vedic,
            "sun_rashi": sun_vedic,
            "planets": vedic_planets,
            "houses": vedic_houses,
            "navamsa_houses": navamsa_houses,
            "mahadasha": mahadasha,
            "current_dasha": current_dasha,
            "dasha_2027_mid": dasha_2027_mid,
            "vedic_aspects": vedic_aspects,
            "disclaimer": "Astronomical positions are computed from JPL DE421 with Lahiri ayanamsa. Astrological interpretations are traditional and not scientifically verified.",
        }
    except Exception:
        logger.exception("Chart calculation failed")
        return {
            "status": "unavailable",
            "reason": "The ephemeris was loaded, but this chart could not be calculated. No positions are shown.",
            "not_calculated": not_calculated,
        }

    return {
        "status": "calculated",
        "source": "JPL DE421 through Skyfield. Geocentric apparent ecliptic longitude of date.",
        "zodiac": "tropical",
        "rounded_to": "0.0001 degree, then displayed to the nearest arcminute",
        "utc": utc_moment.replace(microsecond=0).isoformat(),
        "coordinate_precision_note": "A 0.01 degree coordinate error can move the ascendant by a noticeable amount. Houses are more sensitive than planet longitudes.",
        "planets": planets,
        "angles": angles,
        "houses": houses,
        "nodes": nodes,
        "aspects": aspects,
        "vedic": vedic_summary,
        "angle_note": angle_note,
        "not_calculated": not_calculated,
    }


def sun_at_noon_utc(birth_day: date) -> dict | None:
    if not (EPHEMERIS_START <= birth_day <= EPHEMERIS_END):
        return None
    eph, ts, error = load_ephemeris()
    if error:
        return None
    moment = datetime.combine(birth_day, time(12, 0), tzinfo=timezone.utc)
    t = ts.from_datetime(moment)
    longitude = _body_longitude(eph, eph["earth"], "sun", t)
    return _sign_parts(longitude)


def _lunar_phase_info(sun_lon: float, moon_lon: float) -> dict:
    angle = (moon_lon - sun_lon) % 360.0
    illumination = round((1.0 - math.cos(math.radians(angle))) / 2.0 * 100.0, 1)
    tithi_num = int(angle // 12.0) + 1
    paksha = "Shukla Paksha (Waxing)" if angle < 180.0 else "Krishna Paksha (Waning)"
    if angle < 22.5 or angle >= 337.5:
        phase = "New Moon"
    elif angle < 67.5:
        phase = "Waxing Crescent"
    elif angle < 112.5:
        phase = "First Quarter"
    elif angle < 157.5:
        phase = "Waxing Gibbous"
    elif angle < 202.5:
        phase = "Full Moon"
    elif angle < 247.5:
        phase = "Waning Gibbous"
    elif angle < 292.5:
        phase = "Last Quarter"
    else:
        phase = "Waning Crescent"
    return {
        "phase": phase,
        "illumination_percent": illumination,
        "elongation_degrees": round(angle, 2),
        "paksha": paksha,
        "tithi_number": tithi_num,
    }


def sidereal_snapshot_at(moment: datetime) -> dict:
    """Compute sidereal Lahiri positions for all 9 Navagrahas at any UTC moment."""
    utc_moment = moment.astimezone(timezone.utc)
    if not (EPHEMERIS_START <= utc_moment.date() <= EPHEMERIS_END):
        return {"status": "unavailable", "reason": "Date outside JPL DE421 ephemeris range (1900–2050)."}
    eph, ts, error = load_ephemeris()
    if error:
        return {"status": "unavailable", "reason": error}

    t = ts.from_datetime(utc_moment)
    t_prev = ts.from_datetime(utc_moment - timedelta(days=1))
    earth = eph["earth"]
    ayanamsa = _lahiri_ayanamsa(float(t.tt))

    planets = []
    sun_lon = 0.0
    moon_lon = 0.0
    for name, body_name, _kind in PLANET_BODIES[:7]:
        lon_now = _body_longitude(eph, earth, body_name, t)
        lon_prev = _body_longitude(eph, earth, body_name, t_prev)
        if name == "Sun":
            sun_lon = lon_now
        elif name == "Moon":
            moon_lon = lon_now
        trop = _sign_parts(lon_now)
        sid_lon = (lon_now - ayanamsa) % 360.0
        sid = _sign_parts(sid_lon)
        planets.append(
            {
                "name": name,
                "vedic_name": VEDIC_PLANET_NAMES[name],
                "retrograde": _moved_backward(lon_prev, lon_now),
                "tropical_sign": trop["sign"],
                "tropical_label": trop["label"],
                "sign_index": sid["sign_index"],
                "sidereal_sign": VEDIC_SIGNS[sid["sign_index"]],
                "rashi_short": RASHI_SHORT[sid["sign_index"]],
                "sidereal_label": sid["label"],
                "degree": sid["degree"],
                "arcminute": sid["arcminute"],
                "longitude": sid["longitude"],
                **_nakshatra_parts(sid_lon),
            }
        )

    mean_node = _mean_lunar_node(float(t.tt))
    for node_name, vedic_label, trop_lon in [
        ("Rahu", "Rahu (Mean North Node)", mean_node),
        ("Ketu", "Ketu (Mean South Node)", (mean_node + 180.0) % 360.0),
    ]:
        sid_lon = (trop_lon - ayanamsa) % 360.0
        sid = _sign_parts(sid_lon)
        planets.append(
            {
                "name": node_name,
                "vedic_name": vedic_label,
                "retrograde": True,
                "tropical_sign": _sign_parts(trop_lon)["sign"],
                "tropical_label": _sign_parts(trop_lon)["label"],
                "sign_index": sid["sign_index"],
                "sidereal_sign": VEDIC_SIGNS[sid["sign_index"]],
                "rashi_short": RASHI_SHORT[sid["sign_index"]],
                "sidereal_label": sid["label"],
                "degree": sid["degree"],
                "arcminute": sid["arcminute"],
                "longitude": sid["longitude"],
                **_nakshatra_parts(sid_lon),
            }
        )

    return {
        "status": "calculated",
        "timestamp_utc": utc_moment.replace(microsecond=0).isoformat(),
        "ayanamsa": round(ayanamsa, 4),
        "sun_lon": sun_lon,
        "moon_lon": moon_lon,
        "planets": planets,
    }


def compute_2027_transits() -> dict:
    """Compute monthly DE421/Lahiri positions and exact 2027 sign ingress times."""
    global _transits_2027_cache
    if _transits_2027_cache is not None:
        return deepcopy(_transits_2027_cache)

    month_names = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
    ]
    planet_names = ("Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Rahu", "Ketu")
    eph, ts, error = load_ephemeris()
    if error:
        return {"status": "unavailable", "reason": error}

    monthly_snapshots: dict[int, dict] = {}
    ingresses: list[dict] = []
    previous_dt = datetime(2026, 12, 31, 12, 0, tzinfo=timezone.utc)
    previous_signs = {name: _sidereal_transit_sign(previous_dt, name, eph, ts) for name in planet_names}

    # Daily sampling catches retrograde re-entries that midpoint-only comparisons miss.
    # Every detected change is then bisected against the same ephemeris to a second.
    for day_offset in range(1, 367):
        current_dt = datetime(2026, 12, 31, 12, 0, tzinfo=timezone.utc) + timedelta(days=day_offset)
        if current_dt.year > 2027:
            break
        snap = sidereal_snapshot_at(current_dt)
        if snap.get("status") != "calculated":
            return {"status": "unavailable", "reason": snap.get("reason", "Ephemeris unavailable")}

        by_name = {p["name"]: p for p in snap["planets"]}
        if current_dt.day == 15 and current_dt.hour == 12:
            monthly_snapshots[current_dt.month] = snap

        for pname in planet_names:
            cur_idx = by_name[pname]["sign_index"]
            prev_idx = previous_signs[pname]
            if prev_idx != cur_idx:
                ingress_dt = _find_transit_ingress(pname, prev_idx, previous_dt, current_dt, eph, ts)
                ingresses.append(
                    {
                        "month": ingress_dt.month,
                        "month_name": month_names[ingress_dt.month - 1],
                        "planet": pname,
                        "from_sign_index": prev_idx,
                        "to_sign_index": cur_idx,
                        "from_rashi": VEDIC_SIGNS[prev_idx],
                        "to_rashi": VEDIC_SIGNS[cur_idx],
                        "at_utc": ingress_dt.isoformat().replace("+00:00", "Z"),
                    }
                )
            previous_signs[pname] = cur_idx
        previous_dt = current_dt

    ingresses.sort(key=lambda event: event["at_utc"])
    months = []
    for month_number, month_name in enumerate(month_names, start=1):
        snap = monthly_snapshots.get(month_number)
        if not snap:
            return {"status": "unavailable", "reason": f"Missing DE421 midpoint snapshot for {month_name} 2027."}
        by_name = {p["name"]: p for p in snap["planets"]}
        month_ingresses = [event for event in ingresses if event["month"] == month_number]
        months.append({
            "month": month_number,
            "month_name": month_name,
            "label": f"{month_name} 2027",
            "reference_utc": snap["timestamp_utc"],
            "ayanamsa": snap["ayanamsa"],
            "planets": by_name,
            "ingresses": month_ingresses,
        })

    _transits_2027_cache = {
        "status": "calculated",
        "year": 2027,
        "ayanamsa_system": "Lahiri (Chitra Paksha)",
        "ephemeris": "JPL DE421",
        "months": months,
        "ingresses": ingresses,
    }
    return deepcopy(_transits_2027_cache)


def sky_snapshot(moment: datetime | None = None) -> dict:
    utc_moment = (moment or datetime.now(timezone.utc)).astimezone(timezone.utc)
    snap = sidereal_snapshot_at(utc_moment)
    if snap.get("status") != "calculated":
        return snap
    planets_seven = [p for p in snap["planets"] if p["name"] not in {"Rahu", "Ketu"}]
    moon_info = next((p for p in planets_seven if p["name"] == "Moon"), None)
    lunar = _lunar_phase_info(snap["sun_lon"], snap["moon_lon"])
    return {
        "status": "calculated",
        "timestamp_utc": snap["timestamp_utc"],
        "source": "JPL DE421 geocentric apparent longitudes with Lahiri ayanamsa",
        "lunar": lunar,
        "moon_rashi": moon_info["sidereal_sign"] if moon_info else None,
        "moon_nakshatra": (
            f"{moon_info['nakshatra']} (Pada {moon_info['pada']})" if moon_info else None
        ),
        "planets": planets_seven,
        "retrograde_planets": [p["name"] for p in planets_seven if p["retrograde"] and p["name"] not in {"Sun", "Moon"}],
        "disclaimer": "Astronomical positions are computed from JPL DE421. Astrological interpretations are traditional and not scientifically verified.",
    }
