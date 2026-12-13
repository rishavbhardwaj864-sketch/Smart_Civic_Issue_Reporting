"""Route blueprints and role-based access control decorators."""

from functools import wraps
from flask import abort, flash, redirect, url_for
from flask_login import current_user


def citizen_required(view_func):
    """Restrict route access to authenticated citizens (admins redirected to admin portal)."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))
        if current_user.is_admin:
            flash("Administrator accounts should use the Admin Dashboard.", "info")
            return redirect(url_for("admin.dashboard"))
        return view_func(*args, **kwargs)

    return wrapped


def admin_required(view_func):
    """Restrict route access strictly to authenticated administrators."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.admin_login"))
        if not current_user.is_admin:
            abort(403)
        return view_func(*args, **kwargs)

    return wrapped
