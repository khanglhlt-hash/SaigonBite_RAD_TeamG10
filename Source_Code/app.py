# Source_Code/app.py
# Unified SaigonBite OFDH Entry Point (Team G10: Tuan, Khang, Nguyen)
import os
from flask import Flask, render_template, redirect, url_for, request, flash, session
from werkzeug.security import check_password_hash
from common.auth import login_user, logout_user
from common.db import DB_PATH, get_connection
from view.customer_view import customer_bp
from view.kitchen_view import kitchen_bp
from view.order_view import order_bp
from view.catalog_view import catalog_bp
from view.delivery_view import delivery_bp
from view.report_view import report_bp

app = Flask(__name__)
app.secret_key = os.environ.get("SAIGONBITE_SECRET_KEY", "dev-only-change-in-prod-saigonbite")
app.config["DATABASE_PATH"] = DB_PATH

app.register_blueprint(customer_bp)
app.register_blueprint(order_bp)
app.register_blueprint(kitchen_bp)
app.register_blueprint(delivery_bp)
app.register_blueprint(catalog_bp)
app.register_blueprint(report_bp)


@app.route("/")
def index():
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        # 1. Real Customer Login (Email + Password verified via PBKDF2 hash)
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if email and password:
            conn = get_connection()
            try:
                row = conn.execute(
                    """
                    SELECT c.customer_id, c.customer_type, c.full_name, c.password_hash, c.language_pref,
                           lc.phone, lc.is_verified
                    FROM customer c
                    LEFT JOIN local_customer lc ON c.customer_id = lc.customer_id
                    WHERE LOWER(c.email) = ? AND c.status = 'ACTIVE'
                    """,
                    (email,),
                ).fetchone()
            finally:
                conn.close()
            if row and row["password_hash"] and check_password_hash(row["password_hash"], password):
                if row["customer_type"] == "LOCAL" and not row["is_verified"]:
                    session["pending_phone"] = row["phone"]
                    flash("Tai khoan Local chua xac thuc OTP. Vui long nhap ma OTP (123456) de kich hoat.", "warning")
                    return redirect(url_for("customer.register"))
                login_user(row["customer_id"], "CUSTOMER", row["full_name"], customer_type=row["customer_type"], lang=row["language_pref"])
                flash(f"Signed in as {row['full_name']} ({row['customer_type']}).", "success")
                return redirect(url_for("customer.addresses"))
            flash("Invalid email or password.", "danger")
            return render_template("login.html")

        # 2. Demo Mode Quick Role Switcher (for Sprint 2 live presentation)
        demo_role = request.form.get("demo_role")
        if demo_role == "LOCAL":
            login_user(1, "CUSTOMER", "Nguyen Minh Anh", customer_type="LOCAL", lang="VI")
            return redirect(url_for("order_bp.checkout_page"))
        elif demo_role == "TOURIST":
            login_user(3, "CUSTOMER", "John Smith", customer_type="TOURIST", lang="EN")
            return redirect(url_for("order_bp.checkout_page"))
        elif demo_role == "KITCHEN_Q1":
            login_user(1, "KITCHEN", "Le Van Bep 1 (Hub Q1)", hub_id=1)
            return redirect(url_for("kitchen.kds"))
        elif demo_role == "KITCHEN_Q3":
            login_user(2, "KITCHEN", "Pham Thi Bep 3 (Hub Q3)", hub_id=2)
            return redirect(url_for("kitchen.kds"))
        elif demo_role == "SHIPPER_1":
            login_user(3, "SHIPPER", "Nguyen Van Giao 1 (Hub Q1)", hub_id=1)
            return redirect(url_for("delivery_bp.shipper_dashboard"))
        elif demo_role == "SHIPPER_2":
            login_user(4, "SHIPPER", "Tran Van Giao 2 (Hub Q3)", hub_id=2)
            return redirect(url_for("delivery_bp.shipper_dashboard"))
        elif demo_role == "ADMIN":
            login_user(5, "ADMIN", "System Admin")
            return redirect(url_for("catalog_bp.catalog_dashboard"))
        elif demo_role == "MANAGER":
            login_user(6, "MANAGER", "Operations Manager")
            return redirect(url_for("report_bp.report_dashboard"))
        flash("Invalid demo role selection.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    logout_user()
    flash("Signed out successfully.", "info")
    return redirect(url_for("login"))


if __name__ == "__main__":
    debug_mode = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(debug=debug_mode, port=5000)
