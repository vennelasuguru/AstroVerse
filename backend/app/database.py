from collections.abc import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    pass


engine = create_engine(
    f"sqlite:///{settings.database_path}",
    connect_args={"check_same_thread": False},
)


@event.listens_for(engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_schema() -> None:
    """Idempotent lightweight SQLite migration for newly added columns."""
    with engine.begin() as conn:
        cols = {row[1] for row in conn.execute(text("PRAGMA table_info(bookings)")).fetchall()}
        if "astrologer_id" not in cols:
            conn.execute(text("ALTER TABLE bookings ADD COLUMN astrologer_id INTEGER REFERENCES astrologers(id)"))
        if "birth_profile_id" not in cols:
            conn.execute(text("ALTER TABLE bookings ADD COLUMN birth_profile_id INTEGER REFERENCES birth_profiles(id) ON DELETE SET NULL"))

        user_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(users)")).fetchall()}
        if "gender" not in user_cols:
            conn.execute(text("ALTER TABLE users ADD COLUMN gender VARCHAR(32)"))

        bp_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(birth_profiles)")).fetchall()}
        bp_additions = [
            ("full_name", "VARCHAR(120)"),
            ("gender", "VARCHAR(32)"),
            ("country", "VARCHAR(80)"),
            ("state", "VARCHAR(80)"),
            ("district", "VARCHAR(80)"),
            ("city", "VARCHAR(80)"),
            ("area", "VARCHAR(120)"),
            ("street_address", "VARCHAR(240)"),
            ("utc_offset_label", "VARCHAR(32)"),
            ("coordinate_source", "VARCHAR(160)"),
        ]
        for col_name, col_type in bp_additions:
            if col_name not in bp_cols:
                conn.execute(text(f"ALTER TABLE birth_profiles ADD COLUMN {col_name} {col_type}"))

        cr_info = conn.execute(text("PRAGMA table_info(chart_reports)")).fetchall()
        cr_cols = {row[1]: row for row in cr_info}
        if cr_cols:
            # Make birth_date/birth_time/location_name nullable if created by legacy schema, preserving all rows
            birth_date_notnull = cr_cols.get("birth_date", (None, None, None, 0))[3] == 1
            if birth_date_notnull:
                conn.execute(
                    text(
                        """
                        CREATE TABLE chart_reports_migrated (
                            id INTEGER PRIMARY KEY,
                            user_id INTEGER NOT NULL REFERENCES users(id),
                            label VARCHAR(120) NOT NULL,
                            calculation_method VARCHAR(40),
                            first_name VARCHAR(120),
                            starting_syllable VARCHAR(80),
                            nama_rashi VARCHAR(60),
                            janma_rashi VARCHAR(60),
                            nakshatra_pada INTEGER,
                            birth_date DATE,
                            birth_time TIME,
                            location_name VARCHAR(240),
                            sun_sign VARCHAR(40),
                            moon_sign VARCHAR(40),
                            ascendant_sign VARCHAR(40),
                            vedic_lagna VARCHAR(60),
                            vedic_rashi VARCHAR(60),
                            nakshatra VARCHAR(60),
                            payload_json TEXT NOT NULL,
                            created_at DATETIME NOT NULL
                        )
                        """
                    )
                )
                conn.execute(
                    text(
                        """
                        INSERT INTO chart_reports_migrated (
                            id, user_id, label, birth_date, birth_time, location_name,
                            sun_sign, moon_sign, ascendant_sign, vedic_lagna, vedic_rashi,
                            nakshatra, payload_json, created_at
                        )
                        SELECT
                            id, user_id, label, birth_date, birth_time, location_name,
                            sun_sign, moon_sign, ascendant_sign, vedic_lagna, vedic_rashi,
                            nakshatra, payload_json, created_at
                        FROM chart_reports
                        """
                    )
                )
                conn.execute(text("DROP TABLE chart_reports"))
                conn.execute(text("ALTER TABLE chart_reports_migrated RENAME TO chart_reports"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS ix_chart_reports_user_id ON chart_reports (user_id)"))
            else:
                cr_additions = [
                    ("calculation_method", "VARCHAR(40)"),
                    ("first_name", "VARCHAR(120)"),
                    ("starting_syllable", "VARCHAR(80)"),
                    ("nama_rashi", "VARCHAR(60)"),
                    ("janma_rashi", "VARCHAR(60)"),
                    ("nakshatra_pada", "INTEGER"),
                ]
                for col_name, col_type in cr_additions:
                    if col_name not in cr_cols:
                        conn.execute(text(f"ALTER TABLE chart_reports ADD COLUMN {col_name} {col_type}"))


def init_db() -> None:
    from app import models  # noqa: F401
    from app.seed import seed

    Base.metadata.create_all(bind=engine)
    ensure_schema()
    db = SessionLocal()
    try:
        seed(db)
    finally:
        db.close()
