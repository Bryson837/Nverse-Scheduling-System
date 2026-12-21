from functools import wraps
from flask import redirect, url_for, flash
from flask_login import current_user, login_required


def admin_required(f):
    """Restrict a route to admin users only."""
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if not current_user.is_admin():
            flash("Access denied. Admins only.", "danger")
            return redirect(url_for("main.dashboard"))
        return f(*args, **kwargs)
    return decorated
