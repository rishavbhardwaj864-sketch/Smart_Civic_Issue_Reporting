"""Application entry point and Flask app factory."""

import os
import sys
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for
from sqlalchemy import event
from sqlalchemy.engine import Engine
from werkzeug.exceptions import RequestEntityTooLarge

from config import Config
from database.db import csrf, db, login_manager, migrate
from database.models import User


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
    """Ensure SQLite enforces foreign key constraints."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def _bootstrap_admin_from_env() -> None:
    """Create or sync initial admin from environment variables (for cloud hosts without shell)."""
    admin_email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    admin_password = os.environ.get("ADMIN_PASSWORD", "")
    admin_name = os.environ.get("ADMIN_NAME", "Municipal Administrator").strip() or "Municipal Administrator"

    if not admin_email or len(admin_password) < 8:
        return

    existing = User.query.filter_by(email=admin_email).first()
    if existing:
        changed = False
        if existing.role != "admin":
            existing.role = "admin"
            changed = True
        if not existing.check_password(admin_password):
            existing.set_password(admin_password)
            changed = True
        if changed:
            db.session.commit()
        return

    admin = User(name=admin_name, email=admin_email, role="admin")
    admin.set_password(admin_password)
    db.session.add(admin)
    db.session.commit()


def create_app(config_class=Config) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Initialize Flask extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please sign in to access this page."
    login_manager.login_message_category = "warning"

    @login_manager.user_loader
    def load_user(user_id: str):
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    @login_manager.unauthorized_handler
    def handle_unauthorized():
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": "Authentication required."}), 401
        flash("Please sign in to continue.", "warning")
        if request.path.startswith("/admin"):
            return redirect(url_for("auth.admin_login", next=request.path))
        return redirect(url_for("auth.login", next=request.path))

    # Register blueprints
    from routes.admin import admin_bp
    from routes.auth import auth_bp
    from routes.citizen import citizen_bp
    from routes.complaints import complaints_bp
    from routes.tracking import tracking_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(citizen_bp)
    app.register_blueprint(complaints_bp)
    app.register_blueprint(tracking_bp)
    app.register_blueprint(admin_bp)

    # Template helper filters and context processors
    @app.context_processor
    def inject_ui_helpers():
        def status_badge_class(status: str) -> str:
            mapping = {
                "Pending": "badge-status-pending",
                "In Progress": "badge-status-progress",
                "Resolved": "badge-status-resolved",
                "Closed": "badge-status-closed",
            }
            return mapping.get(status, "bg-secondary")

        def priority_badge_class(priority: str) -> str:
            mapping = {
                "Low": "badge-priority-low",
                "Medium": "badge-priority-medium",
                "High": "badge-priority-high",
                "Critical": "badge-priority-critical",
            }
            return mapping.get(priority, "bg-secondary")

        return {
            "status_badge_class": status_badge_class,
            "priority_badge_class": priority_badge_class,
        }

    # Global error handlers
    @app.errorhandler(403)
    def forbidden(_error):
        return (
            render_template(
                "error.html",
                code=403,
                title="Access Denied",
                message="You do not have permission to access this resource.",
            ),
            403,
        )

    @app.errorhandler(404)
    def not_found(_error):
        return (
            render_template(
                "error.html",
                code=404,
                title="Page Not Found",
                message="The requested page or complaint record could not be found.",
            ),
            404,
        )

    @app.errorhandler(RequestEntityTooLarge)
    @app.errorhandler(413)
    def file_too_large(_error):
        flash("Uploaded file is too large. Maximum allowed image size is 5 MB.", "danger")
        if request.referrer:
            return redirect(request.referrer)
        return redirect(url_for("complaints.report_issue"))

    @app.errorhandler(500)
    def internal_error(_error):
        db.session.rollback()
        return (
            render_template(
                "error.html",
                code=500,
                title="Unexpected Server Error",
                message="Something went wrong on our side. Please try again shortly.",
            ),
            500,
        )

    # Auto-create missing SQLite tables when running via app/gunicorn (skip during `flask db` CLI commands)
    if "db" not in sys.argv:
        with app.app_context():
            db.create_all()
            _bootstrap_admin_from_env()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
