import re
from datetime import date, time

from pydantic import BaseModel, Field, field_validator

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^[0-9+\-() ]{7,20}$")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def _clean_text(value: str) -> str:
    return " ".join(value.split())


class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=72)

    @field_validator("name")
    @classmethod
    def name_ok(cls, value: str) -> str:
        cleaned = _clean_text(value)
        if len(cleaned) < 2:
            raise ValueError("Enter your name.")
        return cleaned

    @field_validator("email")
    @classmethod
    def email_ok(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not EMAIL_RE.match(cleaned):
            raise ValueError("Enter a valid email address.")
        return cleaned

    @field_validator("password")
    @classmethod
    def password_ok(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Use a password of 72 bytes or fewer.")
        return value


class LoginIn(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=1, max_length=72)

    @field_validator("email")
    @classmethod
    def email_ok(cls, value: str) -> str:
        return value.strip().lower()


class ProfileIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    phone: str | None = None
    gender: str | None = Field(default=None, max_length=32)

    @field_validator("name")
    @classmethod
    def name_ok(cls, value: str) -> str:
        cleaned = _clean_text(value)
        if len(cleaned) < 2:
            raise ValueError("Enter your name.")
        return cleaned

    @field_validator("phone")
    @classmethod
    def phone_ok(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        cleaned = value.strip()
        if not PHONE_RE.match(cleaned):
            raise ValueError("Enter a phone number using digits, spaces, or + - ( ).")
        return cleaned

    @field_validator("gender")
    @classmethod
    def gender_ok(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = _clean_text(value)
        return cleaned or None


class BirthIn(BaseModel):
    birth_date: date
    birth_time: time
    full_name: str | None = Field(default=None, max_length=120)
    gender: str | None = Field(default=None, max_length=32)
    location_name: str | None = Field(default=None, max_length=240)
    country: str | None = Field(default=None, max_length=80)
    state: str | None = Field(default=None, max_length=80)
    district: str | None = Field(default=None, max_length=80)
    city: str | None = Field(default=None, max_length=80)
    area: str | None = Field(default=None, max_length=120)
    street_address: str | None = Field(default=None, max_length=240)
    latitude: float | None = None
    longitude: float | None = None
    timezone: str | None = Field(default=None, max_length=64)
    coordinate_source: str | None = Field(default=None, max_length=160)
    label: str | None = Field(default=None, max_length=80)
    save: bool = False

    @field_validator("birth_time")
    @classmethod
    def drop_microseconds(cls, value: time) -> time:
        return value.replace(microsecond=0)

    @field_validator(
        "full_name",
        "gender",
        "location_name",
        "country",
        "state",
        "district",
        "city",
        "area",
        "street_address",
        "timezone",
        "coordinate_source",
        "label",
    )
    @classmethod
    def strip_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = _clean_text(value)
        return cleaned or None


class GeocodeIn(BaseModel):
    country: str = Field(default="", max_length=80)
    state: str = Field(default="", max_length=80)
    district: str = Field(default="", max_length=80)
    city: str = Field(default="", max_length=80)
    area: str = Field(default="", max_length=120)
    street_address: str = Field(default="", max_length=240)
    query: str = Field(default="", max_length=240)
    birth_date: date | None = None
    birth_time: time | None = None


class PersonalPredictionIn(BaseModel):
    birth_profile_id: int | None = Field(default=None, gt=0)
    birth: BirthIn | None = None
    refresh: bool = False


class AiChatMessageIn(BaseModel):
    role: str
    content: str = Field(min_length=1, max_length=4000)


class AiChatIn(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    birth_profile_id: int | None = Field(default=None, gt=0)
    birth: BirthIn | None = None
    history: list[AiChatMessageIn] = Field(default_factory=list)


class NumerologyIn(BaseModel):
    birth_date: date


class CompatibilityIn(BaseModel):
    birth_date_a: date
    birth_date_b: date
    name_a: str | None = Field(default=None, max_length=80)
    name_b: str | None = Field(default=None, max_length=80)

    @field_validator("name_a", "name_b")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = _clean_text(value)
        return cleaned or None


class KundliMatchIn(BaseModel):
    person_a: BirthIn
    person_b: BirthIn


class BookingIn(BaseModel):
    service_id: int = Field(gt=0)
    starts_at: str = Field(min_length=10, max_length=40)
    notes: str = Field(default="", max_length=500)
    astrologer_id: int | None = Field(default=None, gt=0)
    birth_profile_id: int | None = Field(default=None, gt=0)

    @field_validator("notes")
    @classmethod
    def notes_ok(cls, value: str) -> str:
        return value.strip()


class BookingRescheduleIn(BaseModel):
    starts_at: str = Field(min_length=10, max_length=40)


class UserRoleIn(BaseModel):
    role: str

    @field_validator("role")
    @classmethod
    def role_ok(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if cleaned not in {"user", "admin"}:
            raise ValueError("Role must be user or admin.")
        return cleaned


class TestimonialPatchIn(BaseModel):
    published: bool


class PasswordChangeIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=72)
    new_password: str = Field(min_length=8, max_length=72)

    @field_validator("new_password")
    @classmethod
    def new_pw_ok(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Use a password of 72 bytes or fewer.")
        return value


class ClientTestimonialIn(BaseModel):
    service_label: str = Field(min_length=2, max_length=120)
    quote: str = Field(min_length=10, max_length=600)

    @field_validator("service_label", "quote")
    @classmethod
    def clean(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("This field is required.")
        return cleaned


class ServiceIn(BaseModel):
    name: str = Field(min_length=3, max_length=120)
    slug: str = Field(min_length=3, max_length=80)
    summary: str = Field(min_length=10, max_length=240)
    description: str = Field(min_length=20, max_length=4000)
    duration_minutes: int = Field(ge=15, le=180)
    price_rupees: int = Field(ge=0, le=1_000_000)
    tool: str | None = Field(default=None, max_length=40)
    active: bool = True

    @field_validator("name", "summary", "description")
    @classmethod
    def clean(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("This field is required.")
        return cleaned

    @field_validator("slug")
    @classmethod
    def slug_ok(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not SLUG_RE.match(cleaned):
            raise ValueError("Use a lowercase slug with hyphens, such as career-astrology.")
        return cleaned

    @field_validator("tool")
    @classmethod
    def tool_ok(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        cleaned = value.strip().lower()
        allowed = {"birth-chart", "compatibility", "numerology"}
        if cleaned not in allowed:
            raise ValueError("Tool must be birth-chart, compatibility, numerology, or empty.")
        return cleaned


class ServiceUpdate(ServiceIn):
    pass


class BookingStatusIn(BaseModel):
    status: str

    @field_validator("status")
    @classmethod
    def status_ok(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if cleaned not in {"pending", "confirmed", "completed", "cancelled"}:
            raise ValueError("Status must be pending, confirmed, completed, or cancelled.")
        return cleaned


class AstrologerIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    role_title: str = Field(min_length=2, max_length=120)
    bio: str = Field(min_length=20, max_length=2000)
    active: bool = True

    @field_validator("name", "role_title", "bio")
    @classmethod
    def clean(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("This field is required.")
        return cleaned


class TestimonialIn(BaseModel):
    author_name: str = Field(min_length=2, max_length=80)
    service_label: str = Field(min_length=2, max_length=120)
    quote: str = Field(min_length=10, max_length=600)
    published: bool = False

    @field_validator("author_name", "service_label", "quote")
    @classmethod
    def clean(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("This field is required.")
        return cleaned


class NamaRashiIn(BaseModel):
    first_name: str = Field(min_length=1, max_length=120)
    language: str = Field(default="English", max_length=20)
    manual_syllable: str | None = Field(default=None, max_length=40)
    include_initials: bool = False
    save: bool = False

    @field_validator("first_name")
    @classmethod
    def name_ok(cls, value: str) -> str:
        cleaned = _clean_text(value)
        if not cleaned:
            raise ValueError("Enter a First Name.")
        return cleaned

    @field_validator("language")
    @classmethod
    def lang_ok(cls, value: str) -> str:
        cleaned = value.strip().capitalize()
        if cleaned not in {"English", "Telugu", "Hindi"}:
            raise ValueError("Language must be English, Telugu, or Hindi.")
        return cleaned


class BirthRashiIn(BaseModel):
    full_name: str = Field(min_length=1, max_length=120)
    birth_date: date
    birth_time: time
    birth_city: str = Field(min_length=1, max_length=120)
    state: str = Field(default="", max_length=80)
    country: str = Field(default="", max_length=80)
    latitude: float | None = None
    longitude: float | None = None
    timezone: str | None = Field(default=None, max_length=64)
    dst_fold: int = Field(default=0, ge=0, le=1)
    save: bool = False

    @field_validator("full_name", "birth_city", "state", "country")
    @classmethod
    def trim_str(cls, value: str) -> str:
        return _clean_text(value)

    @field_validator("birth_date")
    @classmethod
    def valid_date(cls, value: date) -> date:
        if value.year < 1900 or value.year > 2050:
            raise ValueError("Birth date must be between 1900-01-01 and 2050-12-31.")
        return value


class CombinedRashiIn(BirthRashiIn):
    language: str = Field(default="English", max_length=20)
    manual_syllable: str | None = Field(default=None, max_length=40)

    @field_validator("language")
    @classmethod
    def lang_ok(cls, value: str) -> str:
        cleaned = value.strip().capitalize()
        if cleaned not in {"English", "Telugu", "Hindi"}:
            raise ValueError("Language must be English, Telugu, or Hindi.")
        return cleaned
