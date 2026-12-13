"""Authentication routes for Citizens and Administrators."""

import re
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from config import Config
from database.db import db
from database.models import User

auth_bp = Blueprint("auth", __name__)

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def _redirect_for_authenticated_user():
    """Send logged-in users to their role-appropriate dashboard."""
    if current_user.is_admin:
        return redirect(url_for("admin.dashboard"))
    return redirect(url_for("citizen.dashboard"))


@auth_bp.route("/")
def index():
    """Render the public CivicPulse landing page."""
    return render_template("index.html", categories=Config.COMPLAINT_CATEGORIES)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Citizen registration route."""
    if current_user.is_authenticated:
        return _redirect_for_authenticated_user()

    form_data = {"name": "", "email": ""}

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        form_data = {"name": name, "email": email}
        errors = []

        if len(name) < 2 or len(name) > 120:
            errors.append("Full name must be between 2 and 120 characters.")
        if not EMAIL_REGEX.match(email):
            errors.append("Please enter a valid email address.")
        if len(password) < 8:
            errors.append("Password must be at least 8 characters long.")
        if password != confirm_password:
            errors.append("Password and confirm password do not match.")

        if not errors and User.query.filter_by(email=email).first():
            errors.append("An account with this email address already exists.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template("register.html", form_data=form_data), 400

        citizen = User(name=name, email=email, role="citizen")
        citizen.set_password(password)
        db.session.add(citizen)
        db.session.commit()

        flash("Registration successful! Please log in with your email and password.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html", form_data=form_data)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Citizen login route."""
    if current_user.is_authenticated:
        return _redirect_for_authenticated_user()

    email_val = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = bool(request.form.get("remember"))
        email_val = email

        if not email or not password:
            flash("Please provide both email and password.", "danger")
            return render_template("login.html", email=email_val, login_mode="citizen"), 400

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash("Invalid email or password.", "danger")
            return render_template("login.html", email=email_val, login_mode="citizen"), 401

        if user.role == "admin":
            flash(
                "Administrator accounts must sign in through the Administrator Login portal.",
                "warning",
            )
            return redirect(url_for("auth.admin_login"))

        login_user(user, remember=remember)
        flash(f"Welcome back, {user.name}!", "success")

        next_page = request.args.get("next")
        if next_page and next_page.startswith("/") and not next_page.startswith("//"):
            return redirect(next_page)
        return redirect(url_for("citizen.dashboard"))

    return render_template("login.html", email=email_val, login_mode="citizen")


@auth_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    """Dedicated Administrator login route."""
    if current_user.is_authenticated:
        return _redirect_for_authenticated_user()

    email_val = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        email_val = email

        if not email or not password:
            flash("Please provide administrator email and password.", "danger")
            return render_template("login.html", email=email_val, login_mode="admin"), 400

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash("Invalid administrator credentials.", "danger")
            return render_template("login.html", email=email_val, login_mode="admin"), 401

        if user.role != "admin":
            flash(
                "Access denied. This portal is restricted to municipal administrators.",
                "danger",
            )
            return render_template("login.html", email=email_val, login_mode="admin"), 403

        login_user(user)
        flash(f"Signed in to Admin Portal as {user.name}.", "success")
        return redirect(url_for("admin.dashboard"))

    return render_template("login.html", email=email_val, login_mode="admin")


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """Securely log out the current user."""
    was_admin = current_user.is_admin
    logout_user()
    flash("You have been logged out securely.", "info")
    if was_admin:
        return redirect(url_for("auth.admin_login"))
    return redirect(url_for("auth.login"))
