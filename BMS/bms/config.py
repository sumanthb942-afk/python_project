import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
LOCAL_DB_PATH = BASE_DIR / "instance" / "bms_local.db"
load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-change-me")

    # Local-only database. This version intentionally ignores PostgreSQL/pgAdmin URLs
    # so the app runs without PostgreSQL installed or running.
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{LOCAL_DB_PATH}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)

    WTF_CSRF_TIME_LIMIT = 60 * 60 * 4
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024

    ADMIN_NAME = os.getenv("ADMIN_NAME", "Bank Admin")
    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@securebank.com")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "Admin@12345")

    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")
    OPENROUTER_SITE_URL = os.getenv("OPENROUTER_SITE_URL", "http://localhost:5000")
    OPENROUTER_SITE_NAME = os.getenv("OPENROUTER_SITE_NAME", "Secure Bank Management System")

    # memory:// is best for this local SQLite version.
    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
