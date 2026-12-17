"""Authentication and email-OTP password recovery routes for Citizens and Administrators."""

from datetime import timedelta
import re
import secrets
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from config import Config
from database.db import db
from database.models import PasswordResetOTP, User, utc_now
from services.email_service import is_smtp_configured, send_password_reset_otp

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


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    """Request a 6-digit password recovery OTP sent to the user's registered email."""
    if current_user.is_authenticated:
        return _redirect_for_authenticated_user()

    email_val = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        email_val = email

        if not EMAIL_REGEX.match(email):
            flash("Please enter a valid registered email address.", "danger")
            return render_template("forgot_password.html", email=email_val), 400

        if not is_smtp_configured():
            flash(
                "Email OTP service is not configured yet. Please set SMTP_HOST, "
                "SMTP_USERNAME, and SMTP_PASSWORD in your environment variables.",
                "warning",
            )
            return render_template("forgot_password.html", email=email_val), 503

        user = User.query.filter_by(email=email).first()
        if user:
            # Invalidate any previously active unused OTPs for this user
            PasswordResetOTP.query.filter_by(user_id=user.id, is_used=False).update(
                {"is_used": True}
            )
            expiry_mins = int(current_app.config.get("OTP_EXPIRY_MINUTES", 10))
            otp_code = f"{secrets.randbelow(900000) + 100000}"

            otp_entry = PasswordResetOTP(
                user_id=user.id,
                expires_at=utc_now() + timedelta(minutes=expiry_mins),
            )
            otp_entry.set_otp(otp_code)
            db.session.add(otp_entry)
            db.session.commit()

            sent, err = send_password_reset_otp(user.email, user.name, otp_code, expiry_mins)
            if not sent:
                otp_entry.is_used = True
                db.session.commit()
                flash(err or "Failed to send OTP email.", "danger")
                return render_template("forgot_password.html", email=email_val), 502

        session["reset_email"] = email
        flash(
            "If an account exists for that email, a 6-digit OTP has been sent. "
            "Please enter the OTP below to reset your password.",
            "info",
        )
        return redirect(url_for("auth.reset_password"))

    return render_template("forgot_password.html", email=email_val)


@auth_bp.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    """Verify the emailed 6-digit OTP and set a new account password."""
    if current_user.is_authenticated:
        return _redirect_for_authenticated_user()

    email_val = session.get("reset_email", "")

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        otp = request.form.get("otp", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        email_val = email

        errors = []
        if not EMAIL_REGEX.match(email):
            errors.append("Please enter a valid email address.")
        if not otp.isdigit() or len(otp) != 6:
            errors.append("Please enter the 6-digit numeric OTP sent to your email.")
        if len(password) < 8:
            errors.append("New password must be at least 8 characters long.")
        if password != confirm_password:
            errors.append("New password and confirm password do not match.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template("reset_password.html", email=email_val), 400

        user = User.query.filter_by(email=email).first()
        otp_record = None
        if user:
            otp_record = (
                PasswordResetOTP.query.filter_by(user_id=user.id, is_used=False)
                .order_by(PasswordResetOTP.created_at.desc())
                .first()
            )

        if not user or not otp_record:
            flash("Invalid or expired OTP. Please request a new password reset OTP.", "danger")
            return render_template("reset_password.html", email=email_val), 400

        if otp_record.is_expired():
            otp_record.is_used = True
            db.session.commit()
            flash("This OTP has expired. Please request a new OTP.", "warning")
            return redirect(url_for("auth.forgot_password"))

        if otp_record.attempts >= 5:
            otp_record.is_used = True
            db.session.commit()
            flash("Too many incorrect OTP attempts. Please request a new OTP.", "danger")
            return redirect(url_for("auth.forgot_password"))

        if not otp_record.check_otp(otp):
            otp_record.attempts += 1
            if otp_record.attempts >= 5:
                otp_record.is_used = True
                db.session.commit()
                flash("Too many incorrect OTP attempts. Please request a new OTP.", "danger")
                return redirect(url_for("auth.forgot_password"))
            db.session.commit()
            remaining = 5 - otp_record.attempts
            flash(f"Incorrect OTP. {remaining} attempt(s) remaining.", "danger")
            return render_template("reset_password.html", email=email_val), 400

        # Valid OTP: update password and invalidate OTP
        otp_record.is_used = True
        user.set_password(password)
        db.session.commit()
        session.pop("reset_email", None)

        flash("Password reset successful! Please sign in with your new password.", "success")
        if user.is_admin:
            return redirect(url_for("auth.admin_login"))
        return redirect(url_for("auth.login"))

    return render_template("reset_password.html", email=email_val)
