from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from common.auth import require_roles
from controller.order_controller import OrderController
from da.order_da import BusyKitchenError

order_bp = Blueprint("order_bp", __name__, url_prefix="/orders")
order_ctrl = OrderController()


@order_bp.route("/checkout", methods=["GET"])
@require_roles("CUSTOMER")
def checkout_page():
    ctx = order_ctrl.get_checkout_context(
        customer_id=session["user_id"],
        customer_type=session.get("customer_type", "LOCAL"),
        selected_hub_id=request.args.get("hub_id", type=int),
    )
    return render_template("order_placement.html", **ctx)


@order_bp.route("/place", methods=["POST"])
@require_roles("CUSTOMER")
def place_order():
    hub_id = request.form.get("hub_id", type=int)
    address_id = request.form.get("address_id", type=int)
    distance_km = request.form.get("distance_km", type=float)
    if not hub_id or not address_id or distance_km is None:
        flash("Hub, delivery address, and distance are required.", "danger")
        return redirect(url_for("order_bp.checkout_page"))

    item_quantities = {}
    for k, v in request.form.items():
        if k.startswith("qty_"):
            try:
                item_quantities[int(k.split("_", 1)[1])] = int(v)
            except ValueError:
                pass
    try:
        order_id, grand_total = order_ctrl.place_order(
            customer_id=session["user_id"],
            customer_type=session.get("customer_type", "LOCAL"),
            hub_id=hub_id,
            address_id=address_id,
            distance_km=distance_km,
            item_quantities=item_quantities,
            voucher_code=request.form.get("voucher_code", "").strip(),
            payment_method=request.form.get("payment_method", "COD").strip(),
        )
        flash(f"Order #{order_id} placed successfully. Total: {grand_total:,} VND (Status: Placed).", "success")
    except BusyKitchenError as exc:
        flash(f"{exc} Suggested quiet hubs (5% discount): {', '.join(h['hub_name'] for h in exc.suggested_hubs)}", "warning")
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("order_bp.checkout_page", hub_id=hub_id))
