"""Configuration for the RiyamTech Flask application.

All secrets / deployment-specific values come from environment variables.
No credential is hardcoded here. Copy ``.env.example`` (if provided by
deployment) to ``.env`` and fill in the values; see ``run.py``.
"""
import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration."""

    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-secret-key-change-me"

    # Database: DATABASE_URL e.g. sqlite:///instance/riyamtech.db (default)
    # or postgresql://user:password@host:5432/riyamtech
    # Render / Heroku supply postgres://... — SQLAlchemy 2 rejects that
    # scheme, and bare postgresql:// now defaults to the psycopg (v3)
    # driver. Normalise both to postgresql+psycopg2:// (see requirements).
    _DATABASE_URL = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "instance", "riyamtech.db")
    )
    if _DATABASE_URL.startswith("postgres://"):
        _DATABASE_URL = "postgresql+psycopg2://" + _DATABASE_URL[len("postgres://"):]
    elif _DATABASE_URL.startswith("postgresql://"):
        _DATABASE_URL = "postgresql+psycopg2://" + _DATABASE_URL[len("postgresql://"):]
    SQLALCHEMY_DATABASE_URI = _DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Sessions / cookies
    SESSION_COOKIE_HTTPONLY = True
    # Secure cookies only in production (HTTPS). Set SESSION_COOKIE_SECURE=1
    # in production; defaults to False so local http://127.0.0.1:5000 works.
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"
    SESSION_COOKIE_SAMESITE = os.environ.get("SESSION_COOKIE_SAMESITE", "Lax")
    PERMANENT_SESSION_LIFETIME = timedelta(
        minutes=int(os.environ.get("PERMANENT_SESSION_LIFETIME_MINUTES", "120"))
    )

    # Mail (optional — email is skipped, not faked, when unset)
    MAIL_SERVER = os.environ.get("MAIL_SERVER")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", "587"))
    MAIL_USE_TLS = os.environ.get("MAIL_USE_TLS", "1") == "1"
    MAIL_USE_SSL = os.environ.get("MAIL_USE_SSL", "0") == "1"
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = os.environ.get(
        "MAIL_DEFAULT_SENDER", os.environ.get("MAIL_USERNAME") or "noreply@riyamtech.com"
    )
    # Where enquiry / quote notifications go (defaults to the sender).
    MAIL_NOTIFICATION_TO = os.environ.get("MAIL_NOTIFICATION_TO")

    # Admin creation (used only by app.seed.create_admin, never hardcoded)
    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")
    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL")

    # Site
    SITE_URL = os.environ.get("SITE_URL", "https://riyamtech.com")
    SITE_NAME = os.environ.get("SITE_NAME", "RiyamTech")


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
    # Enforce secure cookies in production unless explicitly overridden.
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "1") == "1"


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
