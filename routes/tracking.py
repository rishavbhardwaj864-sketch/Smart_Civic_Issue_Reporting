"""Complaint tracking routes by unique tracking code."""

from flask import Blueprint, flash, render_template, request
from flask_login import current_user, login_required

from database.models import Complaint

tracking_bp = Blueprint("tracking", __name__)


@tracking_bp.route("/track", methods=["GET"])
@login_required
def track_complaint():
    """Search and display status history for a complaint by its unique tracking ID."""
    code = request.args.get("code", "").strip().upper()
    complaint = None
    access_denied = False
    not_found = False

    if code:
        found = Complaint.query.filter(
            Complaint.complaint_code.ilike(code)
        ).first()
        if not found:
            not_found = True
        elif not current_user.is_admin and found.user_id != current_user.id:
            access_denied = True
            flash(
                "Access denied: You can only track complaints submitted from your own account.",
                "danger",
            )
        else:
            complaint = found

    my_codes = []
    if not current_user.is_admin:
        my_codes = (
            Complaint.query.filter_by(user_id=current_user.id)
            .order_by(Complaint.created_at.desc())
            .limit(8)
            .all()
        )

    return render_template(
        "track_complaint.html",
        code=code,
        complaint=complaint,
        access_denied=access_denied,
        not_found=not_found,
        my_codes=my_codes,
    )
