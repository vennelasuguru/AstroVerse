import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    def __init__(self):
        self.base_dir = BASE_DIR
        self.database_url = os.getenv("DATABASE_URL", "").strip()
        database_env = os.getenv("DATABASE_PATH", "").strip()
        self.database_path = Path(database_env) if database_env else BASE_DIR / "astroverse.db"
        self.jwt_secret = os.getenv("JWT_SECRET", "")
        self.jwt_exp_hours = int(os.getenv("JWT_EXP_HOURS", "24"))
        self.admin_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
        self.admin_password = os.getenv("ADMIN_PASSWORD", "")
        self.admin_name = os.getenv("ADMIN_NAME", "AstroVerse Admin").strip() or "AstroVerse Admin"
        self.business_timezone = os.getenv("BUSINESS_TIMEZONE", "Asia/Kolkata").strip() or "Asia/Kolkata"
        self.ephemeris_dir = BASE_DIR / "data"
        self.cors_origins = [
            origin.strip()
            for origin in os.getenv(
                "CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173",
            ).split(",")
            if origin.strip()
        ]

    def validate(self):
        if len(self.jwt_secret) < 32 or "replace-with" in self.jwt_secret:
            raise RuntimeError(
                "JWT_SECRET is missing or still a placeholder. Set a long random value in backend/.env."
            )
        if not self.admin_email or not self.admin_password or "replace-with" in self.admin_password:
            raise RuntimeError(
                "ADMIN_EMAIL and ADMIN_PASSWORD must be set to real local values in backend/.env."
            )
        if self.jwt_exp_hours < 1 or self.jwt_exp_hours > 168:
            raise RuntimeError("JWT_EXP_HOURS must be between 1 and 168.")


settings = Settings()

