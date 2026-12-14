from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Astrologer, Service, Testimonial, User
from app.security import hash_password

SERVICES = [
    {
        "slug": "kundli-reading",
        "name": "Kundli reading",
        "summary": "A scheduled 1-on-1 session to review your birth chart, Lagna, Rashi, Nakshatra, and planetary placements.",
        "description": (
            "A kundli reading appointment is a guided consultation around the birth chart generated from your birth details. "
            "AstroVerse calculates both geocentric tropical longitudes and Lahiri sidereal Kundli positions (Lagna, Rashi, Nakshatra, and Navamsa) "
            "from the JPL DE421 ephemeris. Readings are grounded in traditional astrology and offered for personal reflection, not scientific prediction."
        ),
        "duration_minutes": 45,
        "price_rupees": 0,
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
        "price_rupees": 0,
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
        "price_rupees": 0,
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
        "price_rupees": 0,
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
        "price_rupees": 0,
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
        "price_rupees": 0,
        "tool": None,
    },
]


def seed(db: Session) -> None:
    if db.scalar(select(Service.id).limit(1)) is None:
        for item in SERVICES:
            db.add(Service(**item, active=True))
    else:
        # Ensure all existing services remain preserved and are offered FREE
        for svc in db.scalars(select(Service)).all():
            if svc.price_rupees != 0:
                svc.price_rupees = 0

    if db.scalar(select(Astrologer.id).limit(1)) is None:
        db.add_all(
            [
                Astrologer(
                    name="Acharya Raghav Sharma",
                    role_title="Senior Vedic & Kundli Consultant",
                    bio=(
                        "Specializes in Parashari Kundli reading, Nakshatra analysis, and life-stage timing conversations. "
                        "Focuses on practical clarity and traditional frameworks rather than deterministic claims."
                    ),
                    active=True,
                ),
                Astrologer(
                    name="Elena Vance",
                    role_title="Western Tropical & Synastry Advisor",
                    bio=(
                        "Focuses on tropical natal charts, planetary transits, and relationship sun-sign dynamics "
                        "to help clients reflect on personal patterns and communication."
                    ),
                    active=True,
                ),
                Astrologer(
                    name="AstroVerse Consultation Desk",
                    role_title="General Studio Booking Desk",
                    bio=(
                        "Flexible studio appointment desk on the shared calendar for general consultations, "
                        "numerology reviews, and first-time chart walkthroughs."
                    ),
                    active=True,
                ),
            ]
        )

    if db.scalar(select(Testimonial.id).limit(1)) is None:
        now = datetime.now(timezone.utc)
        db.add_all(
            [
                Testimonial(
                    author_name="Ananya M.",
                    service_label="Kundli reading",
                    quote="Seeing my exact Nakshatra and planetary placements calculated clearly before our 45-minute call made the session deeply thoughtful and grounded.",
                    published=True,
                    created_at=now,
                ),
                Testimonial(
                    author_name="Vikram & Rhea",
                    service_label="Love and relationship compatibility",
                    quote="We appreciated the honest, non-fearmongering approach. The session gave us great language to talk through our differences.",
                    published=True,
                    created_at=now,
                ),
                Testimonial(
                    author_name="Devika K.",
                    service_label="Career astrology",
                    quote="Calm, structured, and realistic guidance. Booking the slot and attaching my saved birth profile took less than two minutes.",
                    published=True,
                    created_at=now,
                ),
            ]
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
