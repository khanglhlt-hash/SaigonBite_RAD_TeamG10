from flask import Blueprint, flash, redirect, render_template, request, url_for
from common.auth import require_roles
from controller.catalog_controller import CatalogController

catalog_bp = Blueprint("catalog_bp", __name__, url_prefix="/admin/catalog")
catalog_ctrl = CatalogController()


@catalog_bp.route("/", methods=["GET"])
@require_roles("ADMIN")
def catalog_dashboard():
    ctx = catalog_ctrl.get_dashboard_data(request.args.get("brand_id", type=int))
    return render_template("catalog_management.html", **ctx)


@catalog_bp.route("/brands/save", methods=["POST"])
@require_roles("ADMIN")
def save_brand():
    try:
        msg = catalog_ctrl.save_brand(
            request.form.get("brand_id", type=int),
            request.form.get("name_vi", ""),
            request.form.get("name_en", ""),
            request.form.get("description_vi", ""),
            request.form.get("description_en", ""),
        )
        flash(msg, "success")
    except Exception as exc:
        flash(str(exc), "danger")
    return redirect(url_for("catalog_bp.catalog_dashboard"))


@catalog_bp.route("/brands/<int:brand_id>/archive", methods=["POST"])
@require_roles("ADMIN")
def archive_brand(brand_id: int):
    flash(catalog_ctrl.archive_brand(brand_id), "warning")
    return redirect(url_for("catalog_bp.catalog_dashboard"))


@catalog_bp.route("/items/save", methods=["POST"])
@require_roles("ADMIN")
def save_menu_item():
    try:
        msg = catalog_ctrl.save_menu_item(
            request.form.get("item_id", type=int),
            request.form.get("brand_id", 0, type=int),
            request.form.get("name_vi", ""),
            request.form.get("name_en", ""),
            request.form.get("description_vi", ""),
            request.form.get("description_en", ""),
            request.form.get("unit_price", 0, type=int),
            request.form.get("category", ""),
        )
        flash(msg, "success")
    except Exception as exc:
        flash(str(exc), "danger")
    return redirect(url_for("catalog_bp.catalog_dashboard"))


@catalog_bp.route("/items/<int:item_id>/archive", methods=["POST"])
@require_roles("ADMIN")
def archive_menu_item(item_id: int):
    flash(catalog_ctrl.archive_menu_item(item_id), "warning")
    return redirect(url_for("catalog_bp.catalog_dashboard"))
