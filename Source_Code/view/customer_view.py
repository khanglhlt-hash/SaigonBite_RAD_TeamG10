# Source_Code/view/customer_view.py
# Author: Nguyen Duy Khang (524H0017)
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from common.auth import login_user, require_roles
from controller.customer_controller import CustomerController

customer_bp = Blueprint("customer", __name__, url_prefix="/uc1")
ctrl = CustomerController()


@customer_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        segment = request.form.get("segment")
        if segment == "LOCAL":
            ok, msg, cid = ctrl.register_local_customer(
                request.form.get("full_name", "").strip(),
                request.form.get("phone", "").strip(),
                request.form.get("email", "").strip(),
                request.form.get("password", ""),
            )
            flash(msg, "success" if ok else "danger")
            if ok:
                session["pending_phone"] = request.form.get("phone", "").strip()
        elif segment == "TOURIST":
            ok, msg, cid = ctrl.register_foreign_tourist(
                request.form.get("full_name", "").strip(),
                request.form.get("passport_no", "").strip(),
                request.form.get("nationality", "").strip(),
                request.form.get("email", "").strip(),
                request.form.get("password", ""),
            )
            flash(msg, "success" if ok else "danger")
            if ok:
                login_user(cid, "CUSTOMER", request.form.get("full_name"), customer_type="TOURIST", lang="EN")
                return redirect(url_for("customer.addresses"))
    return render_template("uc1_register.html", pending_phone=session.get("pending_phone"))


@customer_bp.route("/verify-otp", methods=["POST"])
def verify_otp():
    phone = request.form.get("phone", "").strip()
    otp_code = request.form.get("otp_code", "").strip()
    ok, msg, user = ctrl.verify_local_otp(phone, otp_code)
    flash(msg, "success" if ok else "danger")
    if ok and user:
        session.pop("pending_phone", None)
        login_user(user["customer_id"], "CUSTOMER", user["full_name"], customer_type="LOCAL", lang="VI")
        return redirect(url_for("customer.addresses"))
    return redirect(url_for("customer.register"))


@customer_bp.route("/addresses", methods=["GET"])
@require_roles("CUSTOMER")
def addresses():
    cust, addr_list = ctrl.get_address_dashboard(session["user_id"])
    return render_template("uc1_addresses.html", customer=cust, addresses=addr_list)


@customer_bp.route("/addresses/create", methods=["POST"])
@require_roles("CUSTOMER")
def create_address():
    ok, msg = ctrl.create_delivery_address(
        session["user_id"],
        request.form.get("label", "").strip(),
        request.form.get("street_address", "").strip(),
        request.form.get("lat"),
        request.form.get("lng"),
        request.form.get("hotel_name", "").strip(),
        request.form.get("room_number", "").strip(),
        request.form.get("delivery_note", "").strip(),
        request.form.get("is_default"),
    )
    if not ok:
        flash(msg, "danger")
    else:
        flash(msg, "warning" if "CANH BAO" in msg else "success")
    return redirect(url_for("customer.addresses"))


@customer_bp.route("/addresses/update/<int:address_id>", methods=["POST"])
@require_roles("CUSTOMER")
def update_address(address_id):
    ok, msg = ctrl.update_delivery_address(
        address_id,
        session["user_id"],
        request.form.get("label", "").strip(),
        request.form.get("street_address", "").strip(),
        request.form.get("lat"),
        request.form.get("lng"),
        request.form.get("hotel_name", "").strip(),
        request.form.get("room_number", "").strip(),
        request.form.get("delivery_note", "").strip(),
        request.form.get("is_default"),
    )
    if not ok:
        flash(msg, "danger")
    else:
        flash(msg, "warning" if "CANH BAO" in msg else "success")
    return redirect(url_for("customer.addresses"))


@customer_bp.route("/addresses/delete/<int:address_id>", methods=["POST"])
@require_roles("CUSTOMER")
def delete_address(address_id):
    ok, msg = ctrl.delete_or_archive_address(address_id, session["user_id"])
    flash(msg, "info")
    return redirect(url_for("customer.addresses"))