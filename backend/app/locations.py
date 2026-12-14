"""Location autocomplete, live geocoding (OpenStreetMap Nominatim), and historical timezone lookup.

Unknown place names are never assigned invented coordinates.
"""

from datetime import date, datetime, time
import logging
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import httpx
from timezonefinder import TimezoneFinder

logger = logging.getLogger("astroverse.locations")

_TF: TimezoneFinder | None = None
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
NOMINATIM_HEADERS = {"User-Agent": "AstroVerse-Vedic-Platform/2.0 (local-app)"}

CITIES = [
    {"name": "Ahmedabad", "region": "India", "state": "Gujarat", "district": "Ahmedabad", "country": "India", "latitude": 23.0225, "longitude": 72.5714, "timezone": "Asia/Kolkata"},
    {"name": "Bengaluru", "region": "India", "state": "Karnataka", "district": "Bengaluru Urban", "country": "India", "latitude": 12.9716, "longitude": 77.5946, "timezone": "Asia/Kolkata"},
    {"name": "Chandigarh", "region": "India", "state": "Chandigarh", "district": "Chandigarh", "country": "India", "latitude": 30.7333, "longitude": 76.7794, "timezone": "Asia/Kolkata"},
    {"name": "Chennai", "region": "India", "state": "Tamil Nadu", "district": "Chennai", "country": "India", "latitude": 13.0827, "longitude": 80.2707, "timezone": "Asia/Kolkata"},
    {"name": "Hyderabad", "region": "India", "state": "Telangana", "district": "Hyderabad", "country": "India", "latitude": 17.3850, "longitude": 78.4867, "timezone": "Asia/Kolkata"},
    {"name": "Jaipur", "region": "India", "state": "Rajasthan", "district": "Jaipur", "country": "India", "latitude": 26.9124, "longitude": 75.7873, "timezone": "Asia/Kolkata"},
    {"name": "Kochi", "region": "India", "state": "Kerala", "district": "Ernakulam", "country": "India", "latitude": 9.9312, "longitude": 76.2673, "timezone": "Asia/Kolkata"},
    {"name": "Kolkata", "region": "India", "state": "West Bengal", "district": "Kolkata", "country": "India", "latitude": 22.5726, "longitude": 88.3639, "timezone": "Asia/Kolkata"},
    {"name": "Lucknow", "region": "India", "state": "Uttar Pradesh", "district": "Lucknow", "country": "India", "latitude": 26.8467, "longitude": 80.9462, "timezone": "Asia/Kolkata"},
    {"name": "Mumbai", "region": "India", "state": "Maharashtra", "district": "Mumbai", "country": "India", "latitude": 19.0760, "longitude": 72.8777, "timezone": "Asia/Kolkata"},
    {"name": "New Delhi", "region": "India", "state": "Delhi", "district": "New Delhi", "country": "India", "latitude": 28.6139, "longitude": 77.2090, "timezone": "Asia/Kolkata"},
    {"name": "Pune", "region": "India", "state": "Maharashtra", "district": "Pune", "country": "India", "latitude": 18.5204, "longitude": 73.8567, "timezone": "Asia/Kolkata"},
    {"name": "Varanasi", "region": "India", "state": "Uttar Pradesh", "district": "Varanasi", "country": "India", "latitude": 25.3176, "longitude": 82.9739, "timezone": "Asia/Kolkata"},
    {"name": "Colombo", "region": "Sri Lanka", "state": "Western Province", "district": "Colombo", "country": "Sri Lanka", "latitude": 6.9271, "longitude": 79.8612, "timezone": "Asia/Colombo"},
    {"name": "Dhaka", "region": "Bangladesh", "state": "Dhaka Division", "district": "Dhaka", "country": "Bangladesh", "latitude": 23.8103, "longitude": 90.4125, "timezone": "Asia/Dhaka"},
    {"name": "Karachi", "region": "Pakistan", "state": "Sindh", "district": "Karachi", "country": "Pakistan", "latitude": 24.8607, "longitude": 67.0011, "timezone": "Asia/Karachi"},
    {"name": "Kathmandu", "region": "Nepal", "state": "Bagmati", "district": "Kathmandu", "country": "Nepal", "latitude": 27.7172, "longitude": 85.3240, "timezone": "Asia/Kathmandu"},
    {"name": "Lahore", "region": "Pakistan", "state": "Punjab", "district": "Lahore", "country": "Pakistan", "latitude": 31.5204, "longitude": 74.3587, "timezone": "Asia/Karachi"},
    {"name": "Bangkok", "region": "Thailand", "state": "Bangkok", "district": "Bangkok", "country": "Thailand", "latitude": 13.7563, "longitude": 100.5018, "timezone": "Asia/Bangkok"},
    {"name": "Beijing", "region": "China", "state": "Beijing", "district": "Beijing", "country": "China", "latitude": 39.9042, "longitude": 116.4074, "timezone": "Asia/Shanghai"},
    {"name": "Dubai", "region": "United Arab Emirates", "state": "Dubai", "district": "Dubai", "country": "United Arab Emirates", "latitude": 25.2048, "longitude": 55.2708, "timezone": "Asia/Dubai"},
    {"name": "Hong Kong", "region": "China", "state": "Hong Kong", "district": "Hong Kong", "country": "China", "latitude": 22.3193, "longitude": 114.1694, "timezone": "Asia/Hong_Kong"},
    {"name": "Singapore", "region": "Singapore", "state": "Singapore", "district": "Singapore", "country": "Singapore", "latitude": 1.3521, "longitude": 103.8198, "timezone": "Asia/Singapore"},
    {"name": "Tokyo", "region": "Japan", "state": "Tokyo", "district": "Tokyo", "country": "Japan", "latitude": 35.6762, "longitude": 139.6503, "timezone": "Asia/Tokyo"},
    {"name": "Amsterdam", "region": "Netherlands", "state": "North Holland", "district": "Amsterdam", "country": "Netherlands", "latitude": 52.3676, "longitude": 4.9041, "timezone": "Europe/Amsterdam"},
    {"name": "Berlin", "region": "Germany", "state": "Berlin", "district": "Berlin", "country": "Germany", "latitude": 52.5200, "longitude": 13.4050, "timezone": "Europe/Berlin"},
    {"name": "Istanbul", "region": "Türkiye", "state": "Istanbul", "district": "Istanbul", "country": "Türkiye", "latitude": 41.0082, "longitude": 28.9784, "timezone": "Europe/Istanbul"},
    {"name": "London", "region": "United Kingdom", "state": "England", "district": "Greater London", "country": "United Kingdom", "latitude": 51.5072, "longitude": -0.1276, "timezone": "Europe/London"},
    {"name": "Madrid", "region": "Spain", "state": "Madrid", "district": "Madrid", "country": "Spain", "latitude": 40.4168, "longitude": -3.7038, "timezone": "Europe/Madrid"},
    {"name": "Moscow", "region": "Russia", "state": "Moscow", "district": "Moscow", "country": "Russia", "latitude": 55.7558, "longitude": 37.6173, "timezone": "Europe/Moscow"},
    {"name": "Paris", "region": "France", "state": "Île-de-France", "district": "Paris", "country": "France", "latitude": 48.8566, "longitude": 2.3522, "timezone": "Europe/Paris"},
    {"name": "Rome", "region": "Italy", "state": "Lazio", "district": "Rome", "country": "Italy", "latitude": 41.9028, "longitude": 12.4964, "timezone": "Europe/Rome"},
    {"name": "Stockholm", "region": "Sweden", "state": "Stockholm", "district": "Stockholm", "country": "Sweden", "latitude": 59.3293, "longitude": 18.0686, "timezone": "Europe/Stockholm"},
    {"name": "Zurich", "region": "Switzerland", "state": "Zurich", "district": "Zurich", "country": "Switzerland", "latitude": 47.3769, "longitude": 8.5417, "timezone": "Europe/Zurich"},
    {"name": "Cairo", "region": "Egypt", "state": "Cairo", "district": "Cairo", "country": "Egypt", "latitude": 30.0444, "longitude": 31.2357, "timezone": "Africa/Cairo"},
    {"name": "Cape Town", "region": "South Africa", "state": "Western Cape", "district": "City of Cape Town", "country": "South Africa", "latitude": -33.9249, "longitude": 18.4241, "timezone": "Africa/Johannesburg"},
    {"name": "Johannesburg", "region": "South Africa", "state": "Gauteng", "district": "City of Johannesburg", "country": "South Africa", "latitude": -26.2041, "longitude": 28.0473, "timezone": "Africa/Johannesburg"},
    {"name": "Nairobi", "region": "Kenya", "state": "Nairobi", "district": "Nairobi", "country": "Kenya", "latitude": -1.2921, "longitude": 36.8219, "timezone": "Africa/Nairobi"},
    {"name": "Boston", "region": "United States", "state": "Massachusetts", "district": "Suffolk", "country": "United States", "latitude": 42.3601, "longitude": -71.0589, "timezone": "America/New_York"},
    {"name": "Chicago", "region": "United States", "state": "Illinois", "district": "Cook", "country": "United States", "latitude": 41.8781, "longitude": -87.6298, "timezone": "America/Chicago"},
    {"name": "Denver", "region": "United States", "state": "Colorado", "district": "Denver", "country": "United States", "latitude": 39.7392, "longitude": -104.9903, "timezone": "America/Denver"},
    {"name": "Honolulu", "region": "United States", "state": "Hawaii", "district": "Honolulu", "country": "United States", "latitude": 21.3069, "longitude": -157.8583, "timezone": "Pacific/Honolulu"},
    {"name": "Houston", "region": "United States", "state": "Texas", "district": "Harris", "country": "United States", "latitude": 29.7604, "longitude": -95.3698, "timezone": "America/Chicago"},
    {"name": "Los Angeles", "region": "United States", "state": "California", "district": "Los Angeles", "country": "United States", "latitude": 34.0522, "longitude": -118.2437, "timezone": "America/Los_Angeles"},
    {"name": "Miami", "region": "United States", "state": "Florida", "district": "Miami-Dade", "country": "United States", "latitude": 25.7617, "longitude": -80.1918, "timezone": "America/New_York"},
    {"name": "New York", "region": "United States", "state": "New York", "district": "New York", "country": "United States", "latitude": 40.7128, "longitude": -74.0060, "timezone": "America/New_York"},
    {"name": "Phoenix", "region": "United States", "state": "Arizona", "district": "Maricopa", "country": "United States", "latitude": 33.4484, "longitude": -112.0740, "timezone": "America/Phoenix"},
    {"name": "San Francisco", "region": "United States", "state": "California", "district": "San Francisco", "country": "United States", "latitude": 37.7749, "longitude": -122.4194, "timezone": "America/Los_Angeles"},
    {"name": "Seattle", "region": "United States", "state": "Washington", "district": "King", "country": "United States", "latitude": 47.6062, "longitude": -122.3321, "timezone": "America/Los_Angeles"},
    {"name": "Washington", "region": "United States", "state": "District of Columbia", "district": "Washington", "country": "United States", "latitude": 38.9072, "longitude": -77.0369, "timezone": "America/New_York"},
    {"name": "Mexico City", "region": "Mexico", "state": "CDMX", "district": "Mexico City", "country": "Mexico", "latitude": 19.4326, "longitude": -99.1332, "timezone": "America/Mexico_City"},
    {"name": "São Paulo", "region": "Brazil", "state": "São Paulo", "district": "São Paulo", "country": "Brazil", "latitude": -23.5505, "longitude": -46.6333, "timezone": "America/Sao_Paulo"},
    {"name": "Toronto", "region": "Canada", "state": "Ontario", "district": "Toronto", "country": "Canada", "latitude": 43.6532, "longitude": -79.3832, "timezone": "America/Toronto"},
    {"name": "Vancouver", "region": "Canada", "state": "British Columbia", "district": "Metro Vancouver", "country": "Canada", "latitude": 49.2827, "longitude": -123.1207, "timezone": "America/Vancouver"},
    {"name": "Auckland", "region": "New Zealand", "state": "Auckland", "district": "Auckland", "country": "New Zealand", "latitude": -36.8485, "longitude": 174.7633, "timezone": "Pacific/Auckland"},
    {"name": "Melbourne", "region": "Australia", "state": "Victoria", "district": "Melbourne", "country": "Australia", "latitude": -37.8136, "longitude": 144.9631, "timezone": "Australia/Melbourne"},
    {"name": "Sydney", "region": "Australia", "state": "New South Wales", "district": "Sydney", "country": "Australia", "latitude": -33.8688, "longitude": 151.2093, "timezone": "Australia/Sydney"},
]


def _get_tf() -> TimezoneFinder:
    global _TF
    if _TF is None:
        _TF = TimezoneFinder()
    return _TF


def timezone_for_coords(latitude: float, longitude: float) -> str | None:
    try:
        tz = _get_tf().timezone_at(lat=latitude, lng=longitude)
        if tz:
            ZoneInfo(tz)
        return tz
    except Exception:
        logger.exception("Timezone lookup failed for (%s, %s)", latitude, longitude)
        return None


def historical_timezone_info(
    tz_name: str,
    birth_date: date | None = None,
    birth_time: time | None = None,
) -> dict:
    try:
        zone = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        return {
            "timezone": tz_name,
            "valid": False,
            "utc_offset": None,
            "utc_offset_label": None,
            "tz_abbr": None,
            "dst_active": False,
        }

    ref_date = birth_date or date.today()
    ref_time = birth_time or time(12, 0)
    local_dt = datetime.combine(ref_date, ref_time, tzinfo=zone)
    offset = local_dt.utcoffset()
    total_seconds = int(offset.total_seconds()) if offset is not None else 0
    sign = "+" if total_seconds >= 0 else "-"
    abs_sec = abs(total_seconds)
    hours, rem = divmod(abs_sec, 3600)
    minutes = rem // 60
    offset_str = f"{sign}{hours:02d}:{minutes:02d}"
    abbr = local_dt.tzname() or tz_name
    dst = local_dt.dst()
    dst_active = bool(dst and dst.total_seconds() != 0)
    return {
        "timezone": tz_name,
        "valid": True,
        "utc_offset": offset_str,
        "utc_offset_label": f"UTC{offset_str} ({abbr})",
        "tz_abbr": abbr,
        "dst_active": dst_active,
    }


def search_cities(query: str) -> list[dict]:
    needle = " ".join(query.lower().split())
    if len(needle) < 1:
        return CITIES
    return [
        city
        for city in CITIES
        if needle in city["name"].lower() or needle in city["region"].lower()
    ]


def find_city(name: str) -> dict | None:
    needle = " ".join(name.lower().split())
    for city in CITIES:
        if city["name"].lower() == needle:
            return city
    return None


def _parse_nominatim_item(item: dict) -> dict | None:
    try:
        lat = round(float(item["lat"]), 6)
        lon = round(float(item["lon"]), 6)
    except (KeyError, TypeError, ValueError):
        return None
    addr = item.get("address") or {}
    country = addr.get("country") or ""
    state = addr.get("state") or addr.get("region") or ""
    district = addr.get("state_district") or addr.get("county") or ""
    city = (
        addr.get("city")
        or addr.get("town")
        or addr.get("village")
        or addr.get("municipality")
        or addr.get("hamlet")
        or ""
    )
    area = (
        addr.get("suburb")
        or addr.get("neighbourhood")
        or addr.get("city_district")
        or addr.get("quarter")
        or addr.get("residential")
        or ""
    )
    road_parts = [p for p in [addr.get("house_number"), addr.get("road")] if p]
    street_address = " ".join(road_parts)
    tz_name = timezone_for_coords(lat, lon)
    return {
        "display_name": item.get("display_name") or ", ".join(p for p in [area, city, district, state, country] if p),
        "latitude": lat,
        "longitude": lon,
        "timezone": tz_name,
        "country": country,
        "state": state,
        "district": district,
        "city": city,
        "area": area,
        "street_address": street_address,
        "osm_type": item.get("type") or item.get("class") or "place",
    }


def autocomplete_places(query: str, limit: int = 6) -> dict:
    needle = " ".join(query.split())
    if len(needle) < 2:
        return {"suggestions": [], "source": "idle", "error": None}

    suggestions = []
    live_error = None
    try:
        resp = httpx.get(
            NOMINATIM_URL,
            params={
                "q": needle,
                "format": "json",
                "addressdetails": 1,
                "limit": limit,
            },
            headers=NOMINATIM_HEADERS,
            timeout=5.0,
        )
        resp.raise_for_status()
        for raw in resp.json():
            parsed = _parse_nominatim_item(raw)
            if parsed and parsed["timezone"]:
                suggestions.append({**parsed, "source": "OpenStreetMap Nominatim"})
    except Exception as exc:
        logger.warning("Nominatim autocomplete failed for %r: %s", needle, exc)
        live_error = "Live geocoding service is temporarily unreachable."

    if not suggestions:
        for city in search_cities(needle)[:limit]:
            suggestions.append(
                {
                    "display_name": f"{city['name']}, {city['state']}, {city['country']}",
                    "latitude": city["latitude"],
                    "longitude": city["longitude"],
                    "timezone": city["timezone"],
                    "country": city["country"],
                    "state": city["state"],
                    "district": city["district"],
                    "city": city["name"],
                    "area": "",
                    "street_address": "",
                    "osm_type": "curated_city",
                    "source": "Built-in city gazetteer",
                }
            )

    return {
        "suggestions": suggestions,
        "source": "nominatim" if suggestions and suggestions[0]["source"] == "OpenStreetMap Nominatim" else "gazetteer",
        "error": live_error if not suggestions else None,
    }


def geocode_structured_place(
    country: str = "",
    state: str = "",
    district: str = "",
    city: str = "",
    area: str = "",
    street_address: str = "",
    query: str = "",
    birth_date: date | None = None,
    birth_time: time | None = None,
) -> dict:
    """Resolve structured birth address using live Nominatim geocoding. Never invents coordinates."""
    candidates: list[tuple[str, str]] = []
    if query.strip():
        candidates.append(("full_query", query.strip()))

    tiers = [
        ("street_address", [street_address, area, city, district, state, country]),
        ("area_locality", [area, city, district, state, country]),
        ("city_district", [city, district, state, country]),
        ("city_state", [city, state, country]),
    ]
    seen_q = {c[1].lower() for c in candidates}
    for precision_label, parts in tiers:
        cleaned = [p.strip() for p in parts if p and p.strip()]
        if len(cleaned) >= 1:
            q_str = ", ".join(cleaned)
            if q_str.lower() not in seen_q:
                seen_q.add(q_str.lower())
                candidates.append((precision_label, q_str))

    if not candidates:
        return {
            "resolved": False,
            "error": "Enter your country, state, district, city, area, or address to geocode.",
        }

    live_failed = False
    for precision_label, q_str in candidates:
        try:
            resp = httpx.get(
                NOMINATIM_URL,
                params={
                    "q": q_str,
                    "format": "json",
                    "addressdetails": 1,
                    "limit": 1,
                },
                headers=NOMINATIM_HEADERS,
                timeout=6.0,
            )
            resp.raise_for_status()
            rows = resp.json()
            if rows:
                parsed = _parse_nominatim_item(rows[0])
                if parsed and parsed["timezone"]:
                    tz_info = historical_timezone_info(parsed["timezone"], birth_date, birth_time)
                    return {
                        "resolved": True,
                        "precision": precision_label,
                        "matched_query": q_str,
                        "coordinate_source": f"Geocoded via OpenStreetMap Nominatim ({precision_label})",
                        **parsed,
                        **tz_info,
                    }
        except Exception as exc:
            logger.warning("Nominatim geocode error for %r: %s", q_str, exc)
            live_failed = True
            break

    # Only fall back to built-in exact city match if user provided an exact known city without street/area
    city_probe = city.strip() or query.strip()
    exact_city = find_city(city_probe) if city_probe else None
    if exact_city and not area.strip() and not street_address.strip():
        tz_info = historical_timezone_info(exact_city["timezone"], birth_date, birth_time)
        return {
            "resolved": True,
            "precision": "city_gazetteer",
            "matched_query": exact_city["name"],
            "coordinate_source": "Built-in verified city coordinates",
            "display_name": f"{exact_city['name']}, {exact_city['state']}, {exact_city['country']}",
            "latitude": exact_city["latitude"],
            "longitude": exact_city["longitude"],
            "country": exact_city["country"],
            "state": exact_city["state"],
            "district": exact_city["district"],
            "city": exact_city["name"],
            "area": "",
            "street_address": "",
            "osm_type": "curated_city",
            **tz_info,
        }

    reason = (
        "Live geocoding could not be reached. Please verify your internet connection or enter verified coordinates."
        if live_failed
        else "Could not find this exact birthplace in the geocoder. Check spelling of area/city/district/state/country or pick a suggestion from autocomplete."
    )
    return {"resolved": False, "error": reason}
