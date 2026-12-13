"""Complaint submission, Geoapify autocomplete API proxy, and citizen complaint details."""

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from config import Config
from database.models import Complaint
from routes import citizen_required
from services.complaint_service import create_complaint, validate_and_save_image
from services.location_service import search_india_locations

complaints_bp = Blueprint("complaints", __name__)


def _parse_verified_coordinates(lat_raw: str, lon_raw: str) -> tuple[float | None, float | None]:
    """Parse latitude and longitude strings into floats within valid geographic bounds."""
    try:
        lat = float(lat_raw)
        lon = float(lon_raw)
    except (TypeError, ValueError):
        return None, None

    # Reasonable bounding box around India (lat 6..38, lon 68..98) with small margin
    if not (5.0 <= lat <= 39.0 and 67.0 <= lon <= 99.0):
        return None, None
    return lat, lon


@complaints_bp.route("/api/locations/autocomplete", methods=["GET"])
@login_required
def location_autocomplete():
    """Backend proxy for Geoapify India-wide location autocomplete (keeps API key private)."""
    query = request.args.get("q", "").strip()
    result = search_india_locations(query)
    status_code = 200 if result["success"] or result["error"] is None else 503
    if not result["configured"]:
        status_code = 503
    return jsonify(result), status_code


@complaints_bp.route("/complaints/report", methods=["GET", "POST"])
@login_required
@citizen_required
def report_issue():
    """Render and process the citizen civic complaint registration form."""
    form_data = {
        "title": "",
        "description": "",
        "category": "",
        "address": "",
        "latitude": "",
        "longitude": "",
        "location_verified": "",
    }

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "").strip()
        address = request.form.get("address", "").strip()
        lat_raw = request.form.get("latitude", "").strip()
        lon_raw = request.form.get("longitude", "").strip()
        location_verified = request.form.get("location_verified", "").strip()

        form_data = {
            "title": title,
            "description": description,
            "category": category,
            "address": address,
            "latitude": lat_raw,
            "longitude": lon_raw,
            "location_verified": location_verified,
        }

        errors = []
        if len(title) < 5 or len(title) > 200:
            errors.append("Complaint title must be between 5 and 200 characters.")
        if len(description) < 15:
            errors.append("Please provide a detailed description (at least 15 characters).")
        if category not in Config.COMPLAINT_CATEGORIES:
            errors.append("Please select a valid complaint category.")
        if not address:
            errors.append("Location address is required.")

        lat, lon = _parse_verified_coordinates(lat_raw, lon_raw)
        if location_verified != "1" or lat is None or lon is None:
            errors.append(
                "Please select a verified Indian location from the autocomplete suggestions "
                "so accurate coordinates can be recorded."
            )
            # Ensure stale or invalid coordinates are not kept on re-render
            form_data["latitude"] = ""
            form_data["longitude"] = ""
            form_data["location_verified"] = ""

        if errors:
            for err in errors:
                flash(err, "danger")
            return (
                render_template(
                    "report_issue.html",
                    categories=Config.COMPLAINT_CATEGORIES,
                    form_data=form_data,
                ),
                400,
            )

        image_file = request.files.get("image")
        saved_image_name, img_error = validate_and_save_image(image_file)
        if img_error:
            flash(img_error, "danger")
            return (
                render_template(
                    "report_issue.html",
                    categories=Config.COMPLAINT_CATEGORIES,
                    form_data=form_data,
                ),
                400,
            )

        complaint = create_complaint(
            user_id=current_user.id,
            title=title,
            description=description,
            category=category,
            address=address,
            latitude=lat,
            longitude=lon,
            image_name=saved_image_name,
        )

        flash(
            f"Complaint submitted successfully! Your Tracking ID is {complaint.complaint_code}.",
            "success",
        )
        return redirect(
            url_for("complaints.complaint_detail", complaint_id=complaint.id)
        )

    return render_template(
        "report_issue.html",
        categories=Config.COMPLAINT_CATEGORIES,
        form_data=form_data,
    )


@complaints_bp.route("/complaints/<int:complaint_id>")
@login_required
@citizen_required
def complaint_detail(complaint_id: int):
    """View full details, timeline, and map location for a citizen's own complaint."""
    complaint = Complaint.query.get_or_404(complaint_id)
    if complaint.user_id != current_user.id:
        abort(403)

    return render_template("complaint_details.html", complaint=complaint)
