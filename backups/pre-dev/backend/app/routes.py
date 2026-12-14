from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.astronomy import calculate_chart, ephemeris_status, sun_at_noon_utc
from app.config import settings
from app.database import get_db
from app.horoscopes import SIGNS, reading_for, sign_by_slug
from app.locations import find_city, search_cities
from app.models import Astrologer, BirthProfile, Booking, Service, Testimonial, User
from app.numerology import life_path
from app.schemas import (
    AstrologerIn,
    BirthIn,
    BookingIn,
    BookingStatusIn,
    CompatibilityIn,
    LoginIn,
    NumerologyIn,
    ProfileIn,
    RegisterIn,
    ServiceIn,
    TestimonialIn,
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
        "starts_at": isoformat_utc(booking.starts_at),
        "starts_at_label": local_label(booking.starts_at),
        "status": booking.status,
        "notes": booking.notes,
        "created_at": isoformat_utc(booking.created_at),
        "user": {"id": booking.user.id, "name": booking.user.name, "email": booking.user.email},
    }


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
    if payload.save:
        if user is None:
            raise HTTPException(status_code=401, detail="Sign in before saving birth details.")
        saved = _store_profile(db, user, payload, place)
    return {
        "birth": {
            "birth_date": payload.birth_date.isoformat(),
            "birth_time": payload.birth_time.strftime("%H:%M"),
            "local_time": local_moment.isoformat(),
            **place,
        },
        "saved_profile": profile_public(saved) if saved else None,
        "chart": result,
    }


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


@router.get("/api/me/birth-profiles")
def my_profiles(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(BirthProfile).where(BirthProfile.user_id == user.id).order_by(BirthProfile.created_at.desc()))
    return {"profiles": [profile_public(row) for row in rows]}


@router.delete("/api/me/birth-profiles/{profile_id}")
def delete_profile(profile_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.get(BirthProfile, profile_id)
    if profile is None or profile.user_id != user.id:
        raise HTTPException(status_code=404, detail="That birth profile was not found.")
    db.delete(profile)
    db.commit()
    return {"deleted": profile_id}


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
    return booking_public(booking)


@router.get("/api/bookings")
def my_bookings(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Booking)
        .where(Booking.user_id == user.id)
        .options(selectinload(Booking.service), selectinload(Booking.user))
        .order_by(Booking.starts_at.desc())
    )
    return {"bookings": [booking_public(row) for row in rows]}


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
        .options(selectinload(Booking.service), selectinload(Booking.user))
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
        .options(selectinload(Booking.service), selectinload(Booking.user))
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
