from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from common.auth import require_roles
from controller.delivery_controller import DeliveryController

delivery_bp = Blueprint("delivery_bp", __name__, url_prefix="/delivery")
delivery_ctrl = DeliveryController()


@delivery_bp.route("/dashboard", methods=["GET"])
@require_roles("SHIPPER")
def shipper_dashboard():
    ctx = delivery_ctrl.get_dashboard_data(session["user_id"])
    return render_template("shipper_delivery.html", **ctx)


@delivery_bp.route("/tasks/<int:task_id>/pickup", methods=["POST"])
@require_roles("SHIPPER")
def pickup_task(task_id: int):
    try:
        oid = delivery_ctrl.pickup_task(task_id, session["user_id"])
        flash(f"Claimed Task #{task_id}. Order #{oid} is now OutForDelivery.", "success")
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("delivery_bp.shipper_dashboard"))


@delivery_bp.route("/tasks/<int:task_id>/complete", methods=["POST"])
@require_roles("SHIPPER")
def complete_task(task_id: int):
    cod = request.form.get("cod_collected", 0, type=int)
    try:
        oid = delivery_ctrl.complete_task(task_id, session["user_id"], cod)
        flash(f"Order #{oid} marked as Delivered (COD collected: {cod:,} VND).", "success")
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("delivery_bp.shipper_dashboard"))


@delivery_bp.route("/tasks/<int:task_id>/fail", methods=["POST"])
@require_roles("SHIPPER")
def fail_task(task_id: int):
    try:
        oid = delivery_ctrl.fail_task(
            task_id, session["user_id"],
            request.form.get("failure_reason", ""),
            request.form.get("failure_photo_path", ""),
        )
        flash(f"Order #{oid} marked as DeliveryFailed with proof recorded.", "warning")
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("delivery_bp.shipper_dashboard"))


@delivery_bp.route("/cod/settle", methods=["POST"])
@require_roles("SHIPPER")
def settle_cod():
    hub_id = request.form.get("hub_id", session.get("hub_id") or 1, type=int)
    handed = request.form.get("handed_over_amount", 0, type=int)
    try:
        res = delivery_ctrl.settle_cod(session["user_id"], hub_id, handed)
        if res.settlement_status == "Settled":
            flash(f"Shift COD reconciled cleanly: {res.handed_over_amount:,} VND (SETTLED).", "success")
        else:
            flash(f"COD discrepancy detected: {res.discrepancy_amount:+,} VND (DISCREPANCY_FLAGGED).", "warning")
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("delivery_bp.shipper_dashboard"))
