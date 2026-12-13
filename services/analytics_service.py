"""Real-time SQLite database analytics service for the Admin Dashboard."""

from datetime import datetime, timezone
from sqlalchemy import func

from config import Config
from database.db import db
from database.models import Complaint


def get_dashboard_summary() -> dict:
    """Return aggregate complaint counts by status."""
    status_counts = dict(
        db.session.query(Complaint.status, func.count(Complaint.id))
        .group_by(Complaint.status)
        .all()
    )
    total = sum(status_counts.values())
    pending = status_counts.get("Pending", 0)
    in_progress = status_counts.get("In Progress", 0)
    resolved = status_counts.get("Resolved", 0)
    closed = status_counts.get("Closed", 0)

    return {
        "total": total,
        "pending": pending,
        "in_progress": in_progress,
        "resolved": resolved,
        "closed": closed,
        "resolution_rate": round(((resolved + closed) / total) * 100, 1) if total else 0.0,
    }


def _last_n_months_labels(months: int = 6) -> list[tuple[str, str]]:
    """Return ordered list of (YYYY-MM, Mon YYYY) tuples ending at current month."""
    now = datetime.now(timezone.utc)
    year = now.year
    month = now.month
    result = []
    for _ in range(months):
        key = f"{year:04d}-{month:02d}"
        label = datetime(year, month, 1).strftime("%b %Y")
        result.append((key, label))
        month -= 1
        if month == 0:
            month = 12
            year -= 1
    result.reverse()
    return result


def get_admin_chart_data() -> dict:
    """
    Build real database-backed datasets for all 4 Chart.js admin charts:
    1. Complaints by category
    2. Complaints by status
    3. Monthly complaint statistics (last 6 months)
    4. Resolved vs Pending complaints
    """
    # 1. Category breakdown
    category_rows = dict(
        db.session.query(Complaint.category, func.count(Complaint.id))
        .group_by(Complaint.category)
        .all()
    )
    categories = Config.COMPLAINT_CATEGORIES
    category_counts = [category_rows.get(cat, 0) for cat in categories]

    # 2. Status breakdown
    status_rows = dict(
        db.session.query(Complaint.status, func.count(Complaint.id))
        .group_by(Complaint.status)
        .all()
    )
    statuses = Config.COMPLAINT_STATUSES
    status_counts = [status_rows.get(st, 0) for st in statuses]

    # 3. Monthly statistics (SQLite strftime('%Y-%m', created_at))
    month_slots = _last_n_months_labels(6)
    monthly_rows = dict(
        db.session.query(
            func.strftime("%Y-%m", Complaint.created_at),
            func.count(Complaint.id),
        )
        .group_by(func.strftime("%Y-%m", Complaint.created_at))
        .all()
    )
    monthly_labels = [label for _, label in month_slots]
    monthly_counts = [monthly_rows.get(key, 0) for key, _ in month_slots]

    # 4. Resolved vs Pending (Resolved+Closed vs Pending+In Progress, plus exact labels)
    pending_count = status_rows.get("Pending", 0)
    resolved_count = status_rows.get("Resolved", 0)
    in_progress_count = status_rows.get("In Progress", 0)
    closed_count = status_rows.get("Closed", 0)

    return {
        "by_category": {
            "labels": categories,
            "counts": category_counts,
        },
        "by_status": {
            "labels": statuses,
            "counts": status_counts,
        },
        "monthly": {
            "labels": monthly_labels,
            "counts": monthly_counts,
        },
        "resolved_vs_pending": {
            "labels": ["Resolved", "Pending", "In Progress", "Closed"],
            "counts": [resolved_count, pending_count, in_progress_count, closed_count],
        },
    }
