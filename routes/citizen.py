"""Citizen portal routes: dashboard, complaint history, and personal map."""

from flask import Blueprint, render_template, request
from flask_login import current_user, login_required
from sqlalchemy import func

from config import Config
from database.db import db
from database.models import Complaint
from routes import citizen_required

citizen_bp = Blueprint("citizen", __name__, url_prefix="/citizen")


@citizen_bp.route("/dashboard")
@login_required
@citizen_required
def dashboard():
    """Render citizen overview dashboard with personal complaint counts and recent issues."""
    status_rows = dict(
        db.session.query(Complaint.status, func.count(Complaint.id))
        .filter(Complaint.user_id == current_user.id)
        .group_by(Complaint.status)
        .all()
    )

    stats = {
        "total": sum(status_rows.values()),
        "pending": status_rows.get("Pending", 0),
        "in_progress": status_rows.get("In Progress", 0),
        "resolved": status_rows.get("Resolved", 0),
        "closed": status_rows.get("Closed", 0),
    }

    recent_complaints = (
        Complaint.query.filter_by(user_id=current_user.id)
        .order_by(Complaint.created_at.desc())
        .limit(5)
        .all()
    )

    return render_template(
        "citizen_dashboard.html",
        stats=stats,
        recent_complaints=recent_complaints,
    )


@citizen_bp.route("/complaints")
@login_required
@citizen_required
def my_complaints():
    """Display all complaints submitted by the logged-in citizen with filters."""
    search = request.args.get("q", "").strip()
    status_filter = request.args.get("status", "").strip()
    category_filter = request.args.get("category", "").strip()

    query = Complaint.query.filter_by(user_id=current_user.id)

    if search:
        pattern = f"%{search}%"
        query = query.filter(
            (Complaint.complaint_code.ilike(pattern)) | (Complaint.title.ilike(pattern))
        )
    if status_filter:
        query = query.filter(Complaint.status == status_filter)
    if category_filter:
        query = query.filter(Complaint.category == category_filter)

    complaints = query.order_by(Complaint.created_at.desc()).all()

    return render_template(
        "my_complaints.html",
        complaints=complaints,
        categories=Config.COMPLAINT_CATEGORIES,
        statuses=Config.COMPLAINT_STATUSES,
        filters={"q": search, "status": status_filter, "category": category_filter},
    )


@citizen_bp.route("/map")
@login_required
@citizen_required
def my_map():
    """Interactive map showing only the logged-in citizen's complaints."""
    complaints = (
        Complaint.query.filter_by(user_id=current_user.id)
        .order_by(Complaint.created_at.desc())
        .all()
    )
    mapped_points = []
    missing_coords_count = 0

    for item in complaints:
        if item.has_coordinates():
            mapped_points.append(
                item.to_map_dict(
                    detail_url=f"/complaints/{item.id}"
                )
            )
        else:
            missing_coords_count += 1

    return render_template(
        "map.html",
        map_scope="citizen",
        mapped_points=mapped_points,
        missing_coords_count=missing_coords_count,
        total_complaints=len(complaints),
        categories=Config.COMPLAINT_CATEGORIES,
        statuses=Config.COMPLAINT_STATUSES,
    )
