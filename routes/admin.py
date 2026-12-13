"""Administrator routes for analytics, complaint management, status updates, and map view."""

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from config import Config
from database.models import Complaint
from routes import admin_required
from services.analytics_service import get_admin_chart_data, get_dashboard_summary
from services.complaint_service import update_complaint_admin

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
@login_required
@admin_required
def dashboard():
    """Admin overview dashboard with KPI cards, Chart.js analytics, and recent complaints."""
    summary = get_dashboard_summary()
    chart_data = get_admin_chart_data()
    recent_complaints = (
        Complaint.query.order_by(Complaint.created_at.desc()).limit(6).all()
    )

    return render_template(
        "admin_dashboard.html",
        summary=summary,
        chart_data=chart_data,
        recent_complaints=recent_complaints,
    )


@admin_bp.route("/api/analytics")
@login_required
@admin_required
def analytics_api():
    """JSON endpoint exposing live SQLite complaint analytics for Chart.js."""
    return jsonify(
        {
            "summary": get_dashboard_summary(),
            "charts": get_admin_chart_data(),
        }
    )


@admin_bp.route("/complaints")
@login_required
@admin_required
def manage_complaints():
    """Searchable and filterable table of all civic complaints."""
    search = request.args.get("q", "").strip()
    category_filter = request.args.get("category", "").strip()
    status_filter = request.args.get("status", "").strip()
    priority_filter = request.args.get("priority", "").strip()

    query = Complaint.query

    if search:
        pattern = f"%{search}%"
        query = query.filter(
            (Complaint.complaint_code.ilike(pattern))
            | (Complaint.title.ilike(pattern))
            | (Complaint.address.ilike(pattern))
        )
    if category_filter:
        query = query.filter(Complaint.category == category_filter)
    if status_filter:
        query = query.filter(Complaint.status == status_filter)
    if priority_filter:
        query = query.filter(Complaint.priority == priority_filter)

    complaints = query.order_by(Complaint.created_at.desc()).all()

    return render_template(
        "manage_complaints.html",
        complaints=complaints,
        categories=Config.COMPLAINT_CATEGORIES,
        statuses=Config.COMPLAINT_STATUSES,
        priorities=Config.COMPLAINT_PRIORITIES,
        filters={
            "q": search,
            "category": category_filter,
            "status": status_filter,
            "priority": priority_filter,
        },
    )


@admin_bp.route("/complaints/<int:complaint_id>")
@login_required
@admin_required
def complaint_details(complaint_id: int):
    """Detailed admin inspection view for a single complaint."""
    complaint = Complaint.query.get_or_404(complaint_id)
    return render_template(
        "admin_complaint_details.html",
        complaint=complaint,
        statuses=Config.COMPLAINT_STATUSES,
        priorities=Config.COMPLAINT_PRIORITIES,
    )


@admin_bp.route("/complaints/<int:complaint_id>/update", methods=["POST"])
@login_required
@admin_required
def update_complaint(complaint_id: int):
    """Update complaint status and priority, recording status history."""
    complaint = Complaint.query.get_or_404(complaint_id)

    new_status = request.form.get("status", "").strip()
    new_priority = request.form.get("priority", "").strip()
    remarks = request.form.get("remarks", "").strip()

    if new_status not in Config.COMPLAINT_STATUSES:
        flash("Invalid complaint status selected.", "danger")
        return redirect(url_for("admin.complaint_details", complaint_id=complaint.id))

    if new_priority not in Config.COMPLAINT_PRIORITIES:
        flash("Invalid priority level selected.", "danger")
        return redirect(url_for("admin.complaint_details", complaint_id=complaint.id))

    updated, message = update_complaint_admin(
        complaint=complaint,
        admin_user_id=current_user.id,
        new_status=new_status,
        new_priority=new_priority,
        remarks=remarks,
    )
    flash(message, "success" if updated else "info")
    return redirect(url_for("admin.complaint_details", complaint_id=complaint.id))


@admin_bp.route("/map")
@login_required
@admin_required
def map_view():
    """Interactive Leaflet map displaying all citizen complaints across India."""
    status_filter = request.args.get("status", "").strip()
    category_filter = request.args.get("category", "").strip()

    query = Complaint.query
    if status_filter:
        query = query.filter(Complaint.status == status_filter)
    if category_filter:
        query = query.filter(Complaint.category == category_filter)

    complaints = query.order_by(Complaint.created_at.desc()).all()

    mapped_points = []
    missing_coords_count = 0

    for item in complaints:
        if item.has_coordinates():
            mapped_points.append(
                item.to_map_dict(
                    detail_url=url_for("admin.complaint_details", complaint_id=item.id)
                )
            )
        else:
            missing_coords_count += 1

    return render_template(
        "map.html",
        map_scope="admin",
        mapped_points=mapped_points,
        missing_coords_count=missing_coords_count,
        total_complaints=len(complaints),
        categories=Config.COMPLAINT_CATEGORIES,
        statuses=Config.COMPLAINT_STATUSES,
        filters={"status": status_filter, "category": category_filter},
    )
