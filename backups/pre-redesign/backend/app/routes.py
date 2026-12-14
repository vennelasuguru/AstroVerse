import json
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.ashtakoota import ashtakoota_match
from app.astronomy import calculate_chart, ephemeris_status, sky_snapshot, sun_at_noon_utc
from app.config import settings
from app.database import get_db
from app.horoscopes import SIGNS, reading_for, sign_by_slug
from app.locations import find_city, search_cities
from app.models import Astrologer, BirthProfile, Booking, ChartReport, Service, Testimonial, User
from app.numerology import life_path
from app.schemas import (
    AstrologerIn,
    BirthIn,
    BookingIn,
    BookingRescheduleIn,
    BookingStatusIn,
    ClientTestimonialIn,
    CompatibilityIn,
    KundliMatchIn,
    LoginIn,
    NumerologyIn,
    PasswordChangeIn,
    ProfileIn,
    RegisterIn,
    ServiceIn,
    TestimonialIn,
    TestimonialPatchIn,
    UserRoleIn,
)
from app.security import (
    bearer_scheme,
    create_access_token,
    get_current_user,
    hash_password,
    require_admin,
    verify_password,
)

router = APIRouter()
ELEMENTS = {
    "Aries": "Fire",
    "Leo": "Fire",
    "Sagittarius": "Fire",
    "Taurus": "Earth",
    "Virgo": "Earth",
    "Capricorn": "Earth",
    "Gemini": "Air",
    "Libra": "Air",
    "Aquarius": "Air",
    "Cancer": "Water",
    "Scorpio": "Water",
    "Pisces": "Water",
}
ELEMENT_NOTES = {
    frozenset({"Fire"}): "Both Suns are in fire signs. Traditional correspondence: a shared style of directness. This is not a prediction.",
    frozenset({"Earth"}): "Both Suns are in earth signs. Traditional correspondence: a shared attention to practical matters. This is not a prediction.",
    frozenset({"Air"}): "Both Suns are in air signs. Traditional correspondence: a shared emphasis on ideas and conversation. This is not a prediction.",
    frozenset({"Water"}): "Both Suns are in water signs. Traditional correspondence: a shared emphasis on feeling and memory. This is not a prediction.",
    frozenset({"Fire", "Air"}): "Fire and air are a traditional complementary pair in sun-sign writing. This is a correspondence, not a measure of compatibility.",
    frozenset({"Earth", "Water"}): "Earth and water are a traditional complementary pair in sun-sign writing. This is a correspondence, not a measure of compatibility.",
    frozenset({"Fire", "Earth"}): "Fire and earth are traditionally described as different tempos. This note does not score the relationship.",
    frozenset({"Fire", "Water"}): "Fire and water are traditionally described as different tempos. This note does not score the relationship.",
    frozenset({"Air", "Earth"}): "Air and earth are traditionally described as different tempos. This note does not score the relationship.",
    frozenset({"Air", "Water"}): "Air and water are traditionally described as different tempos. This note does not score the relationship.",
}
SLOT_TIMES = (time(10, 0), time(11, 30), time(13, 0), time(14, 30), time(16, 0))


def business_zone() -> ZoneInfo:
    try:
        return ZoneInfo(settings.business_timezone)
    except ZoneInfoNotFoundError:
        raise HTTPException(status_code=500, detail="BUSINESS_TIMEZONE in the server configuration is invalid.")


def isoformat_utc(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).replace(microsecond=0).isoformat()


def local_label(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    local = value.astimezone(business_zone())
    return local.strftime("%A, %d %B %Y · %H:%M") + f" ({settings.business_timezone})"


def user_public(user: User) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "phone": user.phone,
        "role": user.role,
        "created_at": isoformat_utc(user.created_at),
    }


def profile_public(profile: BirthProfile) -> dict:
    return {
        "id": profile.id,
        "label": profile.label,
        "birth_date": profile.birth_date.isoformat(),
        "birth_time": profile.birth_time.strftime("%H:%M"),
        "location_name": profile.location_name,
        "latitude": profile.latitude,
        "longitude": profile.longitude,
        "timezone": profile.timezone,
        "created_at": isoformat_utc(profile.created_at),
    }


def service_public(service: Service) -> dict:
    return {
        "id": service.id,
        "slug": service.slug,
        "name": service.name,
        "summary": service.summary,
        "description": service.description,
        "duration_minutes": service.duration_minutes,
        "price_rupees": service.price_rupees,
        "tool": service.tool,
        "active": service.active,
    }


def booking_public(booking: Booking) -> dict:
    return {
        "id": booking.id,
        "service": service_public(booking.service),
        "astrologer": (
            {
                "id": booking.astrologer.id,
                "name": booking.astrologer.name,
                "role_title": booking.astrologer.role_title,
            }
            if booking.astrologer
            else None
        ),
        "birth_profile": profile_public(booking.birth_profile) if booking.birth_profile else None,
        "starts_at": isoformat_utc(booking.starts_at),
        "starts_at_label": local_label(booking.starts_at),
        "status": booking.status,
        "notes": booking.notes,
        "created_at": isoformat_utc(booking.created_at),
        "user": {"id": booking.user.id, "name": booking.user.name, "email": booking.user.email},
    }


def report_public(report: ChartReport, include_payload: bool = False) -> dict:
    data = {
        "id": report.id,
        "label": report.label,
        "birth_date": report.birth_date.isoformat(),
        "birth_time": report.birth_time.strftime("%H:%M"),
        "location_name": report.location_name,
        "sun_sign": report.sun_sign,
        "moon_sign": report.moon_sign,
        "ascendant_sign": report.ascendant_sign,
        "vedic_lagna": report.vedic_lagna,
        "vedic_rashi": report.vedic_rashi,
        "nakshatra": report.nakshatra,
        "created_at": isoformat_utc(report.created_at),
    }
    if include_payload:
        data["payload"] = json.loads(report.payload_json)
    return data


def resolve_place(payload: BirthIn) -> dict:
    if payload.location_name:
        city = find_city(payload.location_name)
        if city is not None:
            return {
                "location_name": f"{city['name']}, {city['region']}",
                "latitude": city["latitude"],
                "longitude": city["longitude"],
                "timezone": city["timezone"],
                "coordinate_source": "Built-in city list, rounded to 0.01 degree. A live geocoder is not configured.",
            }
    if payload.latitude is None or payload.longitude is None or not payload.timezone:
        raise HTTPException(
            status_code=422,
            detail=(
                "That place is not in the city list. Choose a listed city, or enter latitude, longitude, "
                "and an IANA timezone. Coordinates are not guessed."
            ),
        )
    if not -90 <= payload.latitude <= 90 or not -180 <= payload.longitude <= 180:
        raise HTTPException(status_code=422, detail="Latitude must be between -90 and 90, and longitude between -180 and 180.")
    try:
        ZoneInfo(payload.timezone)
    except ZoneInfoNotFoundError:
        raise HTTPException(status_code=422, detail="Enter a valid IANA timezone such as Asia/Kolkata.")
    return {
        "location_name": payload.location_name or "Custom coordinates",
        "latitude": round(payload.latitude, 4),
        "longitude": round(payload.longitude, 4),
        "timezone": payload.timezone,
        "coordinate_source": "Coordinates typed into the form.",
    }


def slot_instants(day: date) -> list[datetime]:
    zone = business_zone()
    now = datetime.now(timezone.utc)
    today = now.astimezone(zone).date()
    last = today + timedelta(days=21)
    if day < today or day > last:
        raise HTTPException(status_code=422, detail="Choose a date from today through the next 21 days.")
    if day.weekday() == 6:
        return []
    instants = []
    for slot in SLOT_TIMES:
        local = datetime.combine(day, slot, tzinfo=zone)
        instant = local.astimezone(timezone.utc).replace(microsecond=0)
        if instant >= now + timedelta(hours=2):
            instants.append(instant)
    return instants


def taken_slot_keys(db: Session, day: date) -> set[str]:
    start, end = _day_bounds(day)
    rows = db.scalars(
        select(Booking.slot_key).where(
            Booking.starts_at >= start,
            Booking.starts_at < end,
            Booking.active_slot == "1",
        )
    )
    return set(rows)


def get_optional_user(
    db: Session = Depends(get_db),
    credentials=Depends(bearer_scheme),
) -> User | None:
    if credentials is None:
        return None
    return get_current_user(credentials, db)


def _day_bounds(day: date) -> tuple[datetime, datetime]:
    zone = business_zone()
    start = datetime.combine(day, time(0, 0), tzinfo=zone).astimezone(timezone.utc)
    end = start + timedelta(days=1)
    return start, end


@router.get("/api/features")
def features():
    return {
        "features": [
            "Daily, weekly, and monthly sun-sign horoscopes",
            "Tropical birth chart from JPL DE421 when the ephemeris is available",
            "Pythagorean numerology",
            "Sun-sign compatibility from calculated longitudes",
            "Consultation booking",
            "Accounts and saved birth details",
            "Admin booking desk",
        ]
    }


@router.get("/api/locations")
def locations(q: str = Query(default="", max_length=80)):
    return {
        "locations": search_cities(q),
        "note": "Only these cities have coordinates. Other place names are not looked up.",
    }


@router.get("/api/horoscope/signs")
def horoscope_signs():
    return {"signs": SIGNS}


@router.get("/api/sky/today")
def sky_today():
    return sky_snapshot()


@router.get("/api/horoscope/{slug}")
def horoscope_reading(
    slug: str,
    period: str = Query(default="daily"),
    on: date | None = None,
):
    if sign_by_slug(slug) is None:
        raise HTTPException(status_code=404, detail="That zodiac sign is not on this site.")
    if period not in {"daily", "weekly", "monthly"}:
        raise HTTPException(status_code=422, detail="Period must be daily, weekly, or monthly.")
    day = on or datetime.now(business_zone()).date()
    if day.year < 1900 or day.year > 2100:
        raise HTTPException(status_code=422, detail="Choose a date between 1900 and 2100.")
    reading = reading_for(slug, period, day)
    return reading


@router.post("/api/numerology")
def numerology(payload: NumerologyIn):
    if payload.birth_date.year < 1:
        raise HTTPException(status_code=422, detail="Enter a real birth date.")
    return life_path(payload.birth_date)


@router.post("/api/compatibility")
def compatibility(payload: CompatibilityIn):
    first = sun_at_noon_utc(payload.birth_date_a)
    second = sun_at_noon_utc(payload.birth_date_b)
    if first is None or second is None:
        return {
            "status": "unavailable",
            "reason": (
                "Sun positions were not calculated. The ephemeris is unavailable, "
                "or a date is outside 1900–2050. No signs were guessed from the calendar."
            ),
        }
    separation = abs(first["longitude"] - second["longitude"]) % 360
    if separation > 180:
        separation = 360 - separation
    element_a = ELEMENTS[first["sign"]]
    element_b = ELEMENTS[second["sign"]]
    return {
        "status": "calculated",
        "source": "Geocentric apparent tropical longitude of the Sun at 12:00 UTC on each date, from JPL DE421.",
        "boundary_note": (
            "If the Sun changed sign on that date, noon UTC can differ from the sign at the actual birth time. "
            "Use the birth chart when the time and place are known."
        ),
        "person_a": {"name": payload.name_a, "birth_date": payload.birth_date_a.isoformat(), **first, "element": element_a},
        "person_b": {"name": payload.name_b, "birth_date": payload.birth_date_b.isoformat(), **second, "element": element_b},
        "angular_separation": round(separation, 4),
        "traditional_element_note": ELEMENT_NOTES[frozenset({element_a, element_b})],
        "not_calculated": [
            "Synastry aspects",
            "Composite charts",
            "House overlays",
            "A relationship outcome or score",
        ],
    }


@router.post("/api/compatibility/kundli")
def compatibility_kundli(payload: KundliMatchIn):
    place_a = resolve_place(payload.person_a)
    place_b = resolve_place(payload.person_b)
    try:
        zone_a = ZoneInfo(place_a["timezone"])
        zone_b = ZoneInfo(place_b["timezone"])
    except ZoneInfoNotFoundError:
        raise HTTPException(status_code=422, detail="Timezone not available on server.")

    moment_a = datetime.combine(payload.person_a.birth_date, payload.person_a.birth_time, tzinfo=zone_a)
    moment_b = datetime.combine(payload.person_b.birth_date, payload.person_b.birth_time, tzinfo=zone_b)

    chart_a = calculate_chart(moment_a, place_a["latitude"], place_a["longitude"])
    chart_b = calculate_chart(moment_b, place_b["latitude"], place_b["longitude"])
    if chart_a.get("status") != "calculated" or chart_b.get("status") != "calculated":
        return {
            "status": "unavailable",
            "reason": chart_a.get("reason") or chart_b.get("reason") or "Chart positions could not be calculated.",
        }

    moon_a = chart_a["vedic"]["rashi"]["longitude"]
    moon_b = chart_b["vedic"]["rashi"]["longitude"]
    result = ashtakoota_match(moon_a, moon_b)
    return {
        "status": "calculated",
        "person_a_label": payload.person_a.label or "Partner A",
        "person_b_label": payload.person_b.label or "Partner B",
        **result,
    }


@router.post("/api/chart")
def chart(
    payload: BirthIn,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    place = resolve_place(payload)
    try:
        zone = ZoneInfo(place["timezone"])
    except ZoneInfoNotFoundError:
        raise HTTPException(status_code=422, detail="The timezone for this place is not available on the server.")
    local_moment = datetime.combine(payload.birth_date, payload.birth_time, tzinfo=zone)
    result = calculate_chart(local_moment, place["latitude"], place["longitude"])
    saved = None
    saved_report = None
    if payload.save:
        if user is None:
            raise HTTPException(status_code=401, detail="Sign in before saving birth details.")
        saved = _store_profile(db, user, payload, place)
        if result.get("status") == "calculated":
            saved_report = _store_chart_report(db, user, payload, place, local_moment, result)
    return {
        "birth": {
            "birth_date": payload.birth_date.isoformat(),
            "birth_time": payload.birth_time.strftime("%H:%M"),
            "local_time": local_moment.isoformat(),
            **place,
        },
        "saved_profile": profile_public(saved) if saved else None,
        "saved_report": report_public(saved_report) if saved_report else None,
        "chart": result,
    }


def _store_chart_report(
    db: Session,
    user: User,
    payload: BirthIn,
    place: dict,
    local_moment: datetime,
    result: dict,
) -> ChartReport:
    planets = result.get("planets") or []
    angles = result.get("angles") or []
    vedic = result.get("vedic") or {}
    sun = next((p for p in planets if p["name"] == "Sun"), None)
    moon = next((p for p in planets if p["name"] == "Moon"), None)
    asc = next((a for a in angles if a["name"] == "Ascendant"), None)
    v_lagna = vedic.get("lagna") or {}
    v_rashi = vedic.get("rashi") or {}
    full_payload = {
        "birth": {
            "birth_date": payload.birth_date.isoformat(),
            "birth_time": payload.birth_time.strftime("%H:%M"),
            "local_time": local_moment.isoformat(),
            **place,
        },
        "chart": result,
    }
    report = ChartReport(
        user_id=user.id,
        label=payload.label or place["location_name"],
        birth_date=payload.birth_date,
        birth_time=payload.birth_time,
        location_name=place["location_name"],
        sun_sign=sun["sign"] if sun else None,
        moon_sign=moon["sign"] if moon else None,
        ascendant_sign=asc["sign"] if asc else None,
        vedic_lagna=v_lagna.get("sanskrit_sign") or v_lagna.get("sign"),
        vedic_rashi=v_rashi.get("sanskrit_sign") or v_rashi.get("sign"),
        nakshatra=(f"{v_rashi.get('nakshatra')} (Pada {v_rashi.get('pada')})" if v_rashi.get("nakshatra") else None),
        payload_json=json.dumps(full_payload),
        created_at=datetime.now(timezone.utc),
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def _store_profile(db: Session, user: User, payload: BirthIn, place: dict) -> BirthProfile:
    count = db.scalar(select(func.count()).select_from(BirthProfile).where(BirthProfile.user_id == user.id))
    if count is not None and count >= 20:
        raise HTTPException(status_code=422, detail="You can save up to 20 birth profiles. Delete one before adding another.")
    profile = BirthProfile(
        user_id=user.id,
        label=payload.label or place["location_name"],
        birth_date=payload.birth_date,
        birth_time=payload.birth_time,
        location_name=place["location_name"],
        latitude=place["latitude"],
        longitude=place["longitude"],
        timezone=place["timezone"],
        created_at=datetime.now(timezone.utc),
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


@router.post("/api/auth/register")
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == payload.email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user = User(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        phone=None,
        role="user",
        created_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"access_token": create_access_token(user), "token_type": "bearer", "user": user_public(user)}


@router.post("/api/auth/login")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    return {"access_token": create_access_token(user), "token_type": "bearer", "user": user_public(user)}


@router.get("/api/me")
def me(user: User = Depends(get_current_user)):
    return user_public(user)


@router.patch("/api/me")
def update_me(payload: ProfileIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.name = payload.name
    user.phone = payload.phone
    db.commit()
    db.refresh(user)
    return user_public(user)


@router.patch("/api/me/password")
def change_password(
    payload: PasswordChangeIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=401, detail="Current password is incorrect.")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"updated": True}


@router.get("/api/me/birth-profiles")
def my_profiles(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(BirthProfile).where(BirthProfile.user_id == user.id).order_by(BirthProfile.created_at.desc()))
    return {"profiles": [profile_public(row) for row in rows]}


@router.post("/api/me/birth-profiles")
def create_my_profile(payload: BirthIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    place = resolve_place(payload)
    try:
        ZoneInfo(place["timezone"])
    except ZoneInfoNotFoundError:
        raise HTTPException(status_code=422, detail="The timezone for this place is not available on the server.")
    saved = _store_profile(db, user, payload, place)
    return profile_public(saved)


@router.patch("/api/me/birth-profiles/{profile_id}")
def update_my_profile(
    profile_id: int,
    payload: BirthIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.get(BirthProfile, profile_id)
    if profile is None or profile.user_id != user.id:
        raise HTTPException(status_code=404, detail="That birth profile was not found.")
    place = resolve_place(payload)
    try:
        ZoneInfo(place["timezone"])
    except ZoneInfoNotFoundError:
        raise HTTPException(status_code=422, detail="The timezone for this place is not available on the server.")
    profile.label = payload.label or place["location_name"]
    profile.birth_date = payload.birth_date
    profile.birth_time = payload.birth_time
    profile.location_name = place["location_name"]
    profile.latitude = place["latitude"]
    profile.longitude = place["longitude"]
    profile.timezone = place["timezone"]
    db.commit()
    db.refresh(profile)
    return profile_public(profile)


@router.delete("/api/me/birth-profiles/{profile_id}")
def delete_profile(profile_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.get(BirthProfile, profile_id)
    if profile is None or profile.user_id != user.id:
        raise HTTPException(status_code=404, detail="That birth profile was not found.")
    db.delete(profile)
    db.commit()
    return {"deleted": profile_id}


@router.get("/api/me/charts")
def my_charts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(ChartReport).where(ChartReport.user_id == user.id).order_by(ChartReport.created_at.desc()))
    return {"reports": [report_public(row, include_payload=False) for row in rows]}


@router.get("/api/me/charts/{report_id}")
def my_chart_detail(report_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(ChartReport, report_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(status_code=404, detail="That chart report was not found.")
    return report_public(row, include_payload=True)


@router.delete("/api/me/charts/{report_id}")
def delete_chart_report(report_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(ChartReport, report_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(status_code=404, detail="That chart report was not found.")
    db.delete(row)
    db.commit()
    return {"deleted": report_id}


@router.get("/api/services")
def list_services(db: Session = Depends(get_db)):
    rows = db.scalars(select(Service).where(Service.active.is_(True)).order_by(Service.id))
    return {"services": [service_public(row) for row in rows]}


@router.get("/api/services/{slug}")
def service_detail(slug: str, db: Session = Depends(get_db)):
    service = db.scalar(select(Service).where(Service.slug == slug, Service.active.is_(True)))
    if service is None:
        raise HTTPException(status_code=404, detail="That service is not available.")
    return service_public(service)


@router.get("/api/astrologers")
def list_astrologers(db: Session = Depends(get_db)):
    rows = db.scalars(select(Astrologer).where(Astrologer.active.is_(True)).order_by(Astrologer.id))
    return {
        "astrologers": [
            {"id": row.id, "name": row.name, "role_title": row.role_title, "bio": row.bio}
            for row in rows
        ],
        "calendar_note": "All services share one studio calendar.",
    }


@router.get("/api/testimonials")
def list_testimonials(db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Testimonial).where(Testimonial.published.is_(True)).order_by(Testimonial.created_at.desc())
    )
    return {
        "testimonials": [
            {
                "id": row.id,
                "author_name": row.author_name,
                "service_label": row.service_label,
                "quote": row.quote,
            }
            for row in rows
        ],
        "note": "Only notes published by the studio are shown. The software does not verify them.",
    }


@router.post("/api/testimonials")
def submit_client_testimonial(
    payload: ClientTestimonialIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = Testimonial(
        author_name=user.name,
        service_label=payload.service_label,
        quote=payload.quote,
        published=False,
        created_at=datetime.now(timezone.utc),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "published": row.published, "message": "Submitted for studio review."}


@router.get("/api/slots")
def slots(on: date, db: Session = Depends(get_db)):
    instants = slot_instants(on)
    taken = taken_slot_keys(db, on)
    open_slots = []
    for instant in instants:
        key = instant.isoformat()
        if key not in taken:
            open_slots.append({"starts_at": key, "label": local_label(instant)})
    return {
        "date": on.isoformat(),
        "timezone": settings.business_timezone,
        "closed": on.weekday() == 6,
        "slots": open_slots,
        "note": "Monday to Saturday, one shared studio calendar. Sunday is closed. Book at least two hours ahead.",
    }


@router.post("/api/bookings")
def create_booking(payload: BookingIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    service = db.get(Service, payload.service_id)
    if service is None or not service.active:
        raise HTTPException(status_code=404, detail="That service is not available.")
    astrologer = None
    if payload.astrologer_id is not None:
        astrologer = db.get(Astrologer, payload.astrologer_id)
        if astrologer is None or not astrologer.active:
            raise HTTPException(status_code=404, detail="Selected astrologer is not available.")
    birth_profile = None
    if payload.birth_profile_id is not None:
        birth_profile = db.get(BirthProfile, payload.birth_profile_id)
        if birth_profile is None or birth_profile.user_id != user.id:
            raise HTTPException(status_code=404, detail="Selected birth profile was not found.")
    try:
        parsed = datetime.fromisoformat(payload.starts_at.replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(status_code=422, detail="Choose an appointment from the list.")
    if parsed.tzinfo is None:
        raise HTTPException(status_code=422, detail="Choose an appointment from the list.")
    instant = parsed.astimezone(timezone.utc).replace(microsecond=0)
    local_day = instant.astimezone(business_zone()).date()
    try:
        allowed = slot_instants(local_day)
    except HTTPException:
        raise HTTPException(status_code=422, detail="That time is not an open studio slot.")
    if instant not in allowed:
        raise HTTPException(status_code=422, detail="That time is not an open studio slot.")
    booking = Booking(
        user_id=user.id,
        service_id=service.id,
        astrologer_id=astrologer.id if astrologer else None,
        birth_profile_id=birth_profile.id if birth_profile else None,
        starts_at=instant,
        slot_key=instant.isoformat(),
        status="pending",
        notes=payload.notes,
        active_slot="1",
        created_at=datetime.now(timezone.utc),
    )
    db.add(booking)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="That appointment was just taken. Choose another time.")
    db.refresh(booking)
    booking.service = service
    booking.user = user
    booking.astrologer = astrologer
    booking.birth_profile = birth_profile
    return booking_public(booking)


@router.get("/api/bookings")
def my_bookings(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Booking)
        .where(Booking.user_id == user.id)
        .options(
            selectinload(Booking.service),
            selectinload(Booking.user),
            selectinload(Booking.astrologer),
            selectinload(Booking.birth_profile),
        )
        .order_by(Booking.starts_at.desc())
    )
    return {"bookings": [booking_public(row) for row in rows]}


@router.patch("/api/bookings/{booking_id}/cancel")
def cancel_my_booking(booking_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    booking = db.scalar(
        select(Booking)
        .where(Booking.id == booking_id, Booking.user_id == user.id)
        .options(
            selectinload(Booking.service),
            selectinload(Booking.user),
            selectinload(Booking.astrologer),
            selectinload(Booking.birth_profile),
        )
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="That booking was not found.")
    if booking.status == "completed":
        raise HTTPException(status_code=422, detail="Completed bookings cannot be cancelled.")
    if booking.status == "cancelled":
        return booking_public(booking)
    booking.status = "cancelled"
    booking.active_slot = None
    db.commit()
    db.refresh(booking)
    return booking_public(booking)


@router.patch("/api/bookings/{booking_id}/reschedule")
def reschedule_my_booking(
    booking_id: int,
    payload: BookingRescheduleIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    booking = db.scalar(
        select(Booking)
        .where(Booking.id == booking_id, Booking.user_id == user.id)
        .options(
            selectinload(Booking.service),
            selectinload(Booking.user),
            selectinload(Booking.astrologer),
            selectinload(Booking.birth_profile),
        )
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="That booking was not found.")
    if booking.status in {"completed", "cancelled"}:
        raise HTTPException(status_code=422, detail="Only pending or confirmed bookings can be rescheduled.")
    try:
        parsed = datetime.fromisoformat(payload.starts_at.replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(status_code=422, detail="Choose an appointment from the list.")
    if parsed.tzinfo is None:
        raise HTTPException(status_code=422, detail="Choose an appointment from the list.")
    instant = parsed.astimezone(timezone.utc).replace(microsecond=0)
    local_day = instant.astimezone(business_zone()).date()
    try:
        allowed = slot_instants(local_day)
    except HTTPException:
        raise HTTPException(status_code=422, detail="That time is not an open studio slot.")
    if instant not in allowed:
        raise HTTPException(status_code=422, detail="That time is not an open studio slot.")
    booking.starts_at = instant
    booking.slot_key = instant.isoformat()
    booking.status = "pending"
    booking.active_slot = "1"
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="That appointment was just taken. Choose another time.")
    db.refresh(booking)
    return booking_public(booking)


@router.get("/api/admin/stats")
def admin_stats(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    total_users = db.scalar(select(func.count()).select_from(User)) or 0
    active_services = db.scalar(select(func.count()).select_from(Service).where(Service.active.is_(True))) or 0
    bookings = db.scalars(select(Booking).options(selectinload(Booking.service))).all()
    by_status = {"pending": 0, "confirmed": 0, "completed": 0, "cancelled": 0}
    revenue = 0
    for b in bookings:
        by_status[b.status] = by_status.get(b.status, 0) + 1
        if b.status in {"confirmed", "completed"} and b.service:
            revenue += b.service.price_rupees
    return {
        "total_users": total_users,
        "active_services": active_services,
        "total_bookings": len(bookings),
        "bookings_by_status": by_status,
        "confirmed_revenue_rupees": revenue,
    }


@router.get("/api/admin/users")
def admin_users(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()
    payload = []
    for user in users:
        payload.append(
            {
                **user_public(user),
                "birth_profile_count": db.scalar(
                    select(func.count()).select_from(BirthProfile).where(BirthProfile.user_id == user.id)
                ),
                "booking_count": db.scalar(
                    select(func.count()).select_from(Booking).where(Booking.user_id == user.id)
                ),
            }
        )
    return {"users": payload}


@router.patch("/api/admin/users/{user_id}")
def admin_update_user_role(
    user_id: int,
    payload: UserRoleIn,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.id == admin.id and payload.role != "admin":
        raise HTTPException(status_code=422, detail="You cannot remove your own admin role.")
    target.role = payload.role
    db.commit()
    db.refresh(target)
    return user_public(target)


@router.get("/api/admin/services")
def admin_services(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(Service).order_by(Service.id))
    return {"services": [service_public(row) for row in rows]}


@router.post("/api/admin/services")
def admin_create_service(payload: ServiceIn, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if db.scalar(select(Service).where(Service.slug == payload.slug)):
        raise HTTPException(status_code=409, detail="A service with that slug already exists.")
    service = Service(**payload.model_dump())
    db.add(service)
    db.commit()
    db.refresh(service)
    return service_public(service)


@router.patch("/api/admin/services/{service_id}")
def admin_update_service(
    service_id: int,
    payload: ServiceIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    service = db.get(Service, service_id)
    if service is None:
        raise HTTPException(status_code=404, detail="That service was not found.")
    other = db.scalar(select(Service).where(Service.slug == payload.slug, Service.id != service_id))
    if other is not None:
        raise HTTPException(status_code=409, detail="A service with that slug already exists.")
    for key, value in payload.model_dump().items():
        setattr(service, key, value)
    db.commit()
    db.refresh(service)
    return service_public(service)


@router.get("/api/admin/bookings")
def admin_bookings(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Booking)
        .options(
            selectinload(Booking.service),
            selectinload(Booking.user),
            selectinload(Booking.astrologer),
            selectinload(Booking.birth_profile),
        )
        .order_by(Booking.starts_at.asc())
    )
    return {"bookings": [booking_public(row) for row in rows]}


@router.patch("/api/admin/bookings/{booking_id}")
def admin_booking_status(
    booking_id: int,
    payload: BookingStatusIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    booking = db.scalar(
        select(Booking)
        .where(Booking.id == booking_id)
        .options(
            selectinload(Booking.service),
            selectinload(Booking.user),
            selectinload(Booking.astrologer),
            selectinload(Booking.birth_profile),
        )
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="That booking was not found.")
    if payload.status == "cancelled":
        booking.active_slot = None
    else:
        clash = db.scalar(
            select(Booking).where(
                Booking.slot_key == booking.slot_key,
                Booking.active_slot == "1",
                Booking.id != booking.id,
            )
        )
        if clash is not None:
            raise HTTPException(status_code=409, detail="Another active booking already holds that time.")
        booking.active_slot = "1"
    booking.status = payload.status
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Another active booking already holds that time.")
    db.refresh(booking)
    return booking_public(booking)


@router.get("/api/admin/astrologers")
def admin_astrologers(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(Astrologer).order_by(Astrologer.id))
    return {
        "astrologers": [
            {"id": row.id, "name": row.name, "role_title": row.role_title, "bio": row.bio, "active": row.active}
            for row in rows
        ]
    }


@router.post("/api/admin/astrologers")
def admin_create_astrologer(payload: AstrologerIn, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    row = Astrologer(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "name": row.name, "role_title": row.role_title, "bio": row.bio, "active": row.active}


@router.patch("/api/admin/astrologers/{astrologer_id}")
def admin_update_astrologer(
    astrologer_id: int,
    payload: AstrologerIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    row = db.get(Astrologer, astrologer_id)
    if row is None:
        raise HTTPException(status_code=404, detail="That profile was not found.")
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "name": row.name, "role_title": row.role_title, "bio": row.bio, "active": row.active}


@router.get("/api/admin/testimonials")
def admin_testimonials(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(Testimonial).order_by(Testimonial.created_at.desc()))
    return {
        "testimonials": [
            {
                "id": row.id,
                "author_name": row.author_name,
                "service_label": row.service_label,
                "quote": row.quote,
                "published": row.published,
                "created_at": isoformat_utc(row.created_at),
            }
            for row in rows
        ]
    }


@router.post("/api/admin/testimonials")
def admin_create_testimonial(
    payload: TestimonialIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    row = Testimonial(**payload.model_dump(), created_at=datetime.now(timezone.utc))
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "published": row.published}


@router.patch("/api/admin/testimonials/{testimonial_id}")
def admin_toggle_testimonial(
    testimonial_id: int,
    payload: TestimonialPatchIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    row = db.get(Testimonial, testimonial_id)
    if row is None:
        raise HTTPException(status_code=404, detail="That note was not found.")
    row.published = payload.published
    db.commit()
    db.refresh(row)
    return {"id": row.id, "published": row.published}


@router.delete("/api/admin/testimonials/{testimonial_id}")
def admin_delete_testimonial(
    testimonial_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    row = db.get(Testimonial, testimonial_id)
    if row is None:
        raise HTTPException(status_code=404, detail="That note was not found.")
    db.delete(row)
    db.commit()
    return {"deleted": testimonial_id}
