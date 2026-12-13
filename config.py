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
