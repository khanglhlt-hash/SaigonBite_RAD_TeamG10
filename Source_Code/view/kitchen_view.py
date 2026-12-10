# Source_Code/view/kitchen_view.py
# Author: Nguyen Duy Khang (524H0017)
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from common.auth import require_roles
from controller.kitchen_controller import KitchenController

kitchen_bp = Blueprint("kitchen", __name__, url_prefix="/uc8")
ctrl = KitchenController()


@kitchen_bp.route("/kds", methods=["GET"])
@require_roles("KITCHEN")
def kds():
    hub_id = session.get("hub_id", 1)
    orders = ctrl.get_hub_queue(hub_id)
    return render_template("uc8_kds.html", orders=orders, hub_id=hub_id)


@kitchen_bp.route("/accept/<int:order_id>", methods=["POST"])
@require_roles("KITCHEN")
def accept_order(order_id):
    ok, msg = ctrl.accept_order(order_id, session.get("hub_id", 1))
    flash(msg, "success" if ok else "danger")
    return redirect(url_for("kitchen.kds"))


@kitchen_bp.route("/prepare/<int:order_id>", methods=["POST"])
@require_roles("KITCHEN")
def start_prepare(order_id):
    ok, msg = ctrl.start_preparation(order_id, session.get("hub_id", 1))
    flash(msg, "success" if ok else "danger")
    return redirect(url_for("kitchen.kds"))


@kitchen_bp.route("/toggle-item/<int:line_id>", methods=["POST"])
@require_roles("KITCHEN")
def toggle_item(line_id):
    is_prepared = request.form.get("is_prepared") == "1"
    ctrl.toggle_item_prepared(line_id, is_prepared)
    return redirect(url_for("kitchen.kds"))


@kitchen_bp.route("/ready/<int:order_id>", methods=["POST"])
@require_roles("KITCHEN")
def mark_ready(order_id):
    ok, msg = ctrl.mark_order_ready(order_id, session.get("hub_id", 1))
    flash(msg, "success" if ok else "danger")
    return redirect(url_for("kitchen.kds"))


@kitchen_bp.route("/stock-out-reject", methods=["POST"])
@require_roles("KITCHEN")
def stock_out_reject():
    ok, msg = ctrl.report_stock_out_and_reject(
        session.get("hub_id", 1),
        int(request.form.get("item_id")),
        int(request.form.get("order_id")),
        request.form.get("reason", ""),
    )
    flash(msg, "warning" if ok else "danger")
    return redirect(url_for("kitchen.kds"))