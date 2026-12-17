"""SQLAlchemy ORM models for Users, Complaints, and Status History."""

from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from database.db import db


def utc_now():
    """Return current naive UTC datetime for SQLite timestamp compatibility."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    """Represents a registered Citizen or Administrator."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="citizen", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    complaints = db.relationship(
        "Complaint",
        back_populates="citizen",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )
    status_updates = db.relationship(
        "StatusHistory",
        back_populates="updater",
        lazy="dynamic",
        foreign_keys="StatusHistory.updated_by",
    )

    def set_password(self, password: str) -> None:
        """Hash and store a plaintext password securely."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Verify a plaintext password against the stored hash."""
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    def __repr__(self) -> str:
        return f"<User {self.email} ({self.role})>"


class Complaint(db.Model):
    """Represents a civic issue reported by a citizen."""

    __tablename__ = "complaints"

    id = db.Column(db.Integer, primary_key=True)
    complaint_code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(80), nullable=False, index=True)
    address = db.Column(db.String(500), nullable=False)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    image_name = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(30), nullable=False, default="Pending", index=True)
    priority = db.Column(db.String(20), nullable=False, default="Medium", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now, index=True)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=utc_now, onupdate=utc_now
    )

    citizen = db.relationship("User", back_populates="complaints")
    history = db.relationship(
        "StatusHistory",
        back_populates="complaint",
        order_by="StatusHistory.updated_at.asc()",
        cascade="all, delete-orphan",
    )

    def has_coordinates(self) -> bool:
        return self.latitude is not None and self.longitude is not None

    def to_map_dict(self, detail_url: str = "") -> dict:
        """Serialize complaint coordinates and metadata for Leaflet map popups."""
        return {
            "id": self.id,
            "complaint_code": self.complaint_code,
            "title": self.title,
            "category": self.category,
            "status": self.status,
            "priority": self.priority,
            "address": self.address,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "created_at": self.created_at.strftime("%d %b %Y, %I:%M %p"),
            "detail_url": detail_url,
        }

    def __repr__(self) -> str:
        return f"<Complaint {self.complaint_code} [{self.status}]>"


class StatusHistory(db.Model):
    """Audit trail of status changes for a complaint."""

    __tablename__ = "status_history"

    id = db.Column(db.Integer, primary_key=True)
    complaint_id = db.Column(
        db.Integer,
        db.ForeignKey("complaints.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    old_status = db.Column(db.String(30), nullable=True)
    new_status = db.Column(db.String(30), nullable=False)
    updated_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, index=True)
    remarks = db.Column(db.String(500), nullable=True)

    complaint = db.relationship("Complaint", back_populates="history")
    updater = db.relationship(
        "User", back_populates="status_updates", foreign_keys=[updated_by]
    )

    def __repr__(self) -> str:
        return f"<StatusHistory {self.complaint_id}: {self.old_status} -> {self.new_status}>"


class PasswordResetOTP(db.Model):
    """Stores time-limited hashed OTPs for account password recovery."""

    __tablename__ = "password_reset_otps"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    otp_hash = db.Column(db.String(256), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False, index=True)
    attempts = db.Column(db.Integer, nullable=False, default=0)
    is_used = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    user = db.relationship("User", backref=db.backref("reset_otps", cascade="all, delete-orphan"))

    def set_otp(self, otp_code: str) -> None:
        """Hash and store a 6-digit OTP securely."""
        self.otp_hash = generate_password_hash(otp_code)

    def check_otp(self, otp_code: str) -> bool:
        """Verify an OTP candidate against the stored hash."""
        return check_password_hash(self.otp_hash, otp_code)

    def is_expired(self) -> bool:
        return utc_now() > self.expires_at

    def __repr__(self) -> str:
        return f"<PasswordResetOTP user={self.user_id} used={self.is_used}>"
