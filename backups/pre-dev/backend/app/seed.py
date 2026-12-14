from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Astrologer, Service, User
from app.security import hash_password

SERVICES = [
    {
        "slug": "kundli-reading",
        "name": "Kundli reading",
        "summary": "A scheduled session to review your birth details and the tropical positions this site can calculate.",
        "description": (
            "A kundli reading appointment is a conversation about the birth details you submit. "
            "AstroVerse can calculate geocentric tropical longitudes from the JPL DE421 ephemeris. "
            "It does not apply a sidereal ayanamsa, so a Vedic sidereal kundli is not generated on this site. "
            "Bring your birth date, exact time, and a listed city or coordinates to the session."
        ),
        "duration_minutes": 45,
        "price_rupees": 1500,
        "tool": "birth-chart",
    },
    {
        "slug": "compatibility",
        "name": "Love and relationship compatibility",
        "summary": "Compare two Sun positions and book time to discuss the result with the studio.",
        "description": (
            "The compatibility tool reports each person's Sun longitude at 12:00 UTC on the birth date, "
            "the angular separation, and a traditional element note. It is not a full synastry chart and "
            "does not predict the outcome of a relationship. A consultation is the place to discuss the result in context."
        ),
        "duration_minutes": 45,
        "price_rupees": 1200,
        "tool": "compatibility",
    },
    {
        "slug": "career-astrology",
        "name": "Career astrology",
        "summary": "A consultation focused on work, study, and timing questions you want to bring.",
        "description": (
            "Career sessions are conversations. The website does not generate a career prediction, "
            "a job outcome, or a success score. You can prepare a birth chart beforehand and use the "
            "appointment to discuss the questions you care about."
        ),
        "duration_minutes": 45,
        "price_rupees": 1200,
        "tool": None,
    },
    {
        "slug": "marriage-predictions",
        "name": "Marriage consultation",
        "summary": "A consultation for relationship timing questions. The site does not issue a marriage prediction.",
        "description": (
            "This appointment is for clients who want to discuss marriage or partnership questions with the studio. "
            "AstroVerse does not calculate a marriage date or a yes-or-no outcome. "
            "Use the birth chart and compatibility tools for the figures the site can actually compute, then bring your notes to the session."
        ),
        "duration_minutes": 45,
        "price_rupees": 1500,
        "tool": None,
    },
    {
        "slug": "numerology",
        "name": "Numerology",
        "summary": "Calculate a Pythagorean life path number from a birth date, then book a session if you want to discuss it.",
        "description": (
            "The numerology tool reduces the digits of a birth date with the Pythagorean life-path method "
            "and shows each addition step. Master numbers 11, 22, and 33 are kept. "
            "The keyword summary is a description of that traditional system, not a personal forecast."
        ),
        "duration_minutes": 30,
        "price_rupees": 800,
        "tool": "numerology",
    },
    {
        "slug": "consultation",
        "name": "General consultation",
        "summary": "A one-to-one studio appointment for a question you want to discuss in person or online.",
        "description": (
            "Choose a time on the shared studio calendar. After you book, the status stays Pending until "
            "the studio confirms it. Have your birth details saved on your profile if the question depends on them."
        ),
        "duration_minutes": 45,
        "price_rupees": 1000,
        "tool": None,
    },
]


def seed(db: Session) -> None:
    if db.scalar(select(Service.id).limit(1)) is None:
        for item in SERVICES:
            db.add(Service(**item, active=True))

    if db.scalar(select(Astrologer.id).limit(1)) is None:
        db.add(
            Astrologer(
                name="AstroVerse Consultation Desk",
                role_title="Studio booking desk",
                bio=(
                    "Appointments are booked with the AstroVerse studio on one shared calendar. "
                    "This profile is the booking desk, not a biography of a named astrologer. "
                    "Replace this text with a practitioner's own details before presenting it as a personal profile."
                ),
                active=True,
            )
        )

    existing_admin = db.scalar(select(User).where(User.email == settings.admin_email))
    if existing_admin is None:
        db.add(
            User(
                name=settings.admin_name,
                email=settings.admin_email,
                password_hash=hash_password(settings.admin_password),
                phone=None,
                role="admin",
                created_at=datetime.now(timezone.utc),
            )
        )
    db.commit()
