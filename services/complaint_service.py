"""Business logic for complaint creation, image validation, and status updates."""

import os
import secrets
import uuid
from datetime import datetime, timezone

from flask import current_app
from werkzeug.utils import secure_filename

from database.db import db
from database.models import Complaint, StatusHistory


def generate_unique_complaint_code() -> str:
    """Generate a unique human-readable tracking code like CIV-2026-A3F9B2."""
    year = datetime.now(timezone.utc).year
    while True:
        suffix = secrets.token_hex(3).upper()
        code = f"CIV-{year}-{suffix}"
        if not Complaint.query.filter_by(complaint_code=code).first():
            return code


def _is_valid_image_header(stream, ext: str) -> bool:
    """Inspect magic bytes to ensure uploaded file is genuinely PNG, JPEG, or WEBP."""
    pos = stream.tell()
    header = stream.read(16)
    stream.seek(pos)

    if len(header) < 8:
        return False
    if ext == "png":
        return header.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in {"jpg", "jpeg"}:
        return header[:3] == b"\xff\xd8\xff"
    if ext == "webp":
        return header[:4] == b"RIFF" and header[8:12] == b"WEBP"
    return False


def validate_and_save_image(file_storage) -> tuple[str | None, str | None]:
    """
    Validate file extension, size (<= 5 MB), and image signature, then save securely.

    Returns (saved_filename, error_message).
    """
    if not file_storage or not file_storage.filename:
        return None, "Please upload an image showing the civic issue."

    original_name = secure_filename(file_storage.filename)
    if "." not in original_name:
        return None, "Invalid image filename. Allowed formats: PNG, JPG, JPEG, WEBP."

    ext = original_name.rsplit(".", 1)[1].lower()
    allowed = current_app.config.get("ALLOWED_EXTENSIONS", {"png", "jpg", "jpeg", "webp"})
    if ext not in allowed:
        return None, "Unsupported image format. Please upload PNG, JPG, JPEG, or WEBP."

    # Check file size cleanly before writing to disk
    stream = file_storage.stream
    stream.seek(0, os.SEEK_END)
    file_size = stream.tell()
    stream.seek(0)

    max_bytes = current_app.config.get("MAX_CONTENT_LENGTH", 5 * 1024 * 1024)
    if file_size == 0:
        return None, "Uploaded image file is empty."
    if file_size > max_bytes:
        return None, "Image size must not exceed 5 MB."

    if not _is_valid_image_header(stream, ext):
        return None, "The uploaded file does not appear to be a valid image."

    upload_folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_folder, exist_ok=True)

    unique_name = f"{uuid.uuid4().hex}_{original_name}"
    target_path = os.path.join(upload_folder, unique_name)
    file_storage.save(target_path)
    return unique_name, None


def create_complaint(
    user_id: int,
    title: str,
    description: str,
    category: str,
    address: str,
    latitude: float,
    longitude: float,
    image_name: str,
) -> Complaint:
    """Persist a new Complaint and its initial Pending StatusHistory entry."""
    complaint = Complaint(
        complaint_code=generate_unique_complaint_code(),
        user_id=user_id,
        title=title.strip(),
        description=description.strip(),
        category=category.strip(),
        address=address.strip(),
        latitude=latitude,
        longitude=longitude,
        image_name=image_name,
        status="Pending",
        priority="Medium",
    )
    db.session.add(complaint)
    db.session.flush()

    initial_history = StatusHistory(
        complaint_id=complaint.id,
        old_status=None,
        new_status="Pending",
        updated_by=user_id,
        remarks="Complaint registered by citizen.",
    )
    db.session.add(initial_history)
    db.session.commit()
    return complaint


def update_complaint_admin(
    complaint: Complaint,
    admin_user_id: int,
    new_status: str,
    new_priority: str,
    remarks: str = "",
) -> tuple[bool, str]:
    """Update complaint status/priority and record status changes in StatusHistory."""
    old_status = complaint.status
    old_priority = complaint.priority
    cleaned_remarks = (remarks or "").strip()

    status_changed = new_status != old_status
    priority_changed = new_priority != old_priority

    if not status_changed and not priority_changed and not cleaned_remarks:
        return False, "No changes were detected."

    complaint.status = new_status
    complaint.priority = new_priority

    if status_changed:
        note = cleaned_remarks or f"Status updated from {old_status} to {new_status}."
        if priority_changed:
            note += f" (Priority changed from {old_priority} to {new_priority})"
        history_entry = StatusHistory(
            complaint_id=complaint.id,
            old_status=old_status,
            new_status=new_status,
            updated_by=admin_user_id,
            remarks=note,
        )
        db.session.add(history_entry)
    elif priority_changed or cleaned_remarks:
        note_parts = []
        if priority_changed:
            note_parts.append(f"Priority changed from {old_priority} to {new_priority}.")
        if cleaned_remarks:
            note_parts.append(cleaned_remarks)
        history_entry = StatusHistory(
            complaint_id=complaint.id,
            old_status=old_status,
            new_status=new_status,
            updated_by=admin_user_id,
            remarks=" ".join(note_parts),
        )
        db.session.add(history_entry)

    db.session.commit()
    return True, "Complaint updated successfully."
