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
