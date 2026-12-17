"""Application configuration settings loaded from environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Base configuration for the Smart Civic Issue Reporting system."""

    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-civic-secret-key-change-me"

    INSTANCE_DIR = BASE_DIR / "instance"
    SQLALCHEMY_DATABASE_URI = (
        os.environ.get("DATABASE_URL")
        or f"sqlite:///{(INSTANCE_DIR / 'civic.db').as_posix()}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # File Upload Configuration (5 MB max)
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024
    UPLOAD_FOLDER = str(BASE_DIR / "static" / "uploads")
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

    # External API Configuration
    GEOAPIFY_API_KEY = os.environ.get("GEOAPIFY_API_KEY", "").strip()
    GEOAPIFY_AUTOCOMPLETE_URL = "https://api.geoapify.com/v1/geocode/autocomplete"

    # Security
    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # SMTP Email Configuration (for Forgot Password OTP delivery)
    SMTP_HOST = os.environ.get("SMTP_HOST", "").strip()
    SMTP_PORT = int(os.environ.get("SMTP_PORT", "587") or "587")
    SMTP_USERNAME = os.environ.get("SMTP_USERNAME", "").strip()
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "").strip()
    SMTP_FROM_EMAIL = os.environ.get("SMTP_FROM_EMAIL", "").strip() or SMTP_USERNAME
    SMTP_USE_TLS = os.environ.get("SMTP_USE_TLS", "true").strip().lower() in {"1", "true", "yes"}
    OTP_EXPIRY_MINUTES = 10

    # Domain Constants
    COMPLAINT_CATEGORIES = [
        "Road Damage",
        "Garbage Collection",
        "Water Leakage",
        "Drainage Problems",
        "Streetlight Issues",
        "Public Sanitation",
        "Other",
    ]
    COMPLAINT_STATUSES = [
        "Pending",
        "In Progress",
        "Resolved",
        "Closed",
    ]
    COMPLAINT_PRIORITIES = [
        "Low",
        "Medium",
        "High",
        "Critical",
    ]
