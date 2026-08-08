import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # Swap this for a PostgreSQL URI in production, e.g.:
    # postgresql://user:password@host:5432/civic_platform
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'civic_platform.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-secret-change-me")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=12)

    # Escalation ladder: (day_offset, role) — matches the vision doc
    ESCALATION_LADDER = [
        (1, "field_officer"),
        (3, "municipal_commissioner"),
        (5, "district_collector"),
        (7, "state_government"),
        (10, "public_dashboard"),
    ]

    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB
