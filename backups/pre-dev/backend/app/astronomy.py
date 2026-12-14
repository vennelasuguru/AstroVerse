"""Tropical positions from JPL DE421 via Skyfield.

Sidereal longitudes, Placidus houses, and city geocoding are not calculated.
"""

import logging
import math
from datetime import date, datetime, time, timezone, timedelta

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
    minutes = int(round((within - degrees) * 60))
    if minutes == 60:
        minutes = 0
        degrees += 1
    if degrees == 30:
        degrees = 0
        sign_index = (sign_index + 1) % 12
    return {
        "longitude": round(longitude, 4),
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


def _body_longitude(eph, earth, body_name: str, t) -> float:
    from skyfield.framelib import ecliptic_frame

    apparent = earth.at(t).observe(eph[body_name]).apparent()
    _lat, lon, _distance = apparent.frame_latlon(ecliptic_frame)
    return float(lon.degrees) % 360.0


def _moved_backward(previous: float, current: float) -> bool:
    delta = (current - previous + 540.0) % 360.0 - 180.0
    return delta < 0


def calculate_chart(moment: datetime, latitude: float, longitude: float) -> dict:
    if moment.tzinfo is None:
        raise ValueError("Chart time must be timezone-aware.")
    utc_moment = moment.astimezone(timezone.utc)
    birth_day = utc_moment.date()
    not_calculated = [
        {
            "item": "Sidereal and Vedic longitudes",
            "reason": "No ayanamsa is applied. These positions stay in the tropical zodiac.",
        },
        {
            "item": "Placidus, Koch, and whole-sign cusps",
            "reason": "Only equal houses counted from the tropical ascendant are calculated.",
        },
        {
            "item": "Topocentric positions",
            "reason": "Planet longitudes are geocentric apparent positions, not positions from the birthplace horizon.",
        },
        {
            "item": "Osculating lunar nodes",
            "reason": "The node below is the mean node from a published series, not the osculating node.",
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
