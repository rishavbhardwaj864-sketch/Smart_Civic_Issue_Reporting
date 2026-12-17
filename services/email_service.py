"""SMTP email service for sending password recovery OTPs."""

import html
import smtplib
from email.message import EmailMessage
from flask import current_app


def is_smtp_configured() -> bool:
    """Return True when real SMTP credentials are configured."""
    host = current_app.config.get("SMTP_HOST", "")
    user = current_app.config.get("SMTP_USERNAME", "")
    password = current_app.config.get("SMTP_PASSWORD", "")
    if not host or not user or not password:
        return False
    placeholders = {"your_email@gmail.com", "your_16_char_app_password", "changeme"}
    return user.lower() not in placeholders and password.lower() not in placeholders


def send_password_reset_otp(to_email: str, user_name: str, otp_code: str, expiry_minutes: int = 10) -> tuple[bool, str | None]:
    """
    Send a 6-digit password recovery OTP to the user's email address.

    Returns (sent_via_smtp, error_message).
    """
    if not is_smtp_configured():
        return (
            False,
            "Email service (SMTP) is not configured on the server. "
            "Please configure SMTP_HOST, SMTP_USERNAME, and SMTP_PASSWORD in environment variables.",
        )

    host = current_app.config["SMTP_HOST"]
    port = int(current_app.config.get("SMTP_PORT", 587))
    username = current_app.config["SMTP_USERNAME"]
    password = current_app.config["SMTP_PASSWORD"]
    from_email = current_app.config.get("SMTP_FROM_EMAIL") or username
    use_tls = bool(current_app.config.get("SMTP_USE_TLS", True))

    msg = EmailMessage()
    msg["Subject"] = "CivicPulse India — Password Reset OTP"
    msg["From"] = from_email
    msg["To"] = to_email

    plain_body = (
        f"Hello {user_name},\n\n"
        f"We received a request to reset the password for your CivicPulse India account ({to_email}).\n\n"
        f"Your One-Time Password (OTP) is: {otp_code}\n"
        f"This OTP is valid for {expiry_minutes} minutes.\n\n"
        f"If you did not request a password reset, please ignore this email.\n\n"
        f"— CivicPulse India Support"
    )
    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 520px; margin: 0 auto; border: 1px solid #e2e8f0; border-radius: 10px; overflow: hidden;">
      <div style="background: #0f4c81; color: #ffffff; padding: 18px 24px;">
        <h2 style="margin: 0; font-size: 18px;">CivicPulse India — Password Recovery</h2>
      </div>
      <div style="padding: 24px; color: #1e293b;">
        <p style="margin-top: 0;">Hello <strong>{html.escape(user_name)}</strong>,</p>
        <p>Use the following 6-digit One-Time Password (OTP) to reset your account password:</p>
        <div style="background: #f1f5f9; border: 1px dashed #0f4c81; border-radius: 8px; padding: 14px; text-align: center; margin: 18px 0;">
          <span style="font-size: 28px; font-weight: bold; letter-spacing: 6px; color: #0f2942;">{otp_code}</span>
        </div>
        <p style="font-size: 13px; color: #475569;">This OTP expires in <strong>{expiry_minutes} minutes</strong>. Never share it with anyone.</p>
        <p style="font-size: 12px; color: #64748b; margin-bottom: 0;">If you did not request this reset, you can safely ignore this email.</p>
      </div>
    </div>
    """

    msg.set_content(plain_body)
    msg.add_alternative(html_body, subtype="html")

    try:
        with smtplib.SMTP(host, port, timeout=12) as server:
            if use_tls:
                server.starttls()
            server.login(username, password)
            server.send_message(msg)
        return True, None
    except smtplib.SMTPAuthenticationError:
        return False, "SMTP authentication failed. Check SMTP_USERNAME and SMTP_PASSWORD (App Password)."
    except (smtplib.SMTPException, OSError) as exc:
        current_app.logger.error("SMTP error sending OTP: %s", exc)
        return False, "Unable to send OTP email right now. Please verify SMTP settings or try again."
