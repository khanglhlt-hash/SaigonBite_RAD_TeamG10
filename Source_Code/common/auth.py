# Source_Code/common/auth.py
# Author: Nguyen Duy Khang (524H0017)
from functools import wraps
from flask import session, redirect, url_for, flash


def login_user(user_id, role, full_name, hub_id=None, customer_type=None, lang="VI"):
    session["user_id"] = user_id
    session["role"] = role  # CUSTOMER, KITCHEN, SHIPPER, ADMIN, MANAGER
    session["full_name"] = full_name
    session["hub_id"] = hub_id
    session["customer_type"] = customer_type
    session["lang"] = lang


def logout_user():
    session.clear()


def require_roles(*allowed_roles):
    """Decorator kiem tra phan quyen RBAC theo 5 vai tro."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            role = session.get("role")
            if not role:
                flash("Vui long dang nhap de tiep tuc.", "warning")
                return redirect(url_for("login"))
            if role not in allowed_roles:
                flash("Ban khong co quyen truy cap chuc nang nay.", "danger")
                return redirect(url_for("login"))
            return func(*args, **kwargs)
        return wrapper
    return decorator