from datetime import date, timedelta
from flask import Blueprint, Response, flash, redirect, render_template, request, session, url_for
from common.auth import require_roles
from controller.report_controller import ReportController

report_bp = Blueprint("report_bp", __name__, url_prefix="/reports")
report_ctrl = ReportController()


@report_bp.route("/dashboard", methods=["GET"])
@require_roles("MANAGER")
def report_dashboard():
    today = date.today()
    start_date = request.args.get("start_date", (today - timedelta(days=30)).isoformat())
    end_date = request.args.get("end_date", today.isoformat())
    hub_id = request.args.get("hub_id", type=int)
    try:
        ctx = report_ctrl.get_dashboard_data(start_date, end_date, hub_id)
    except ValueError as exc:
        flash(str(exc), "danger")
        meta = report_ctrl.list_metadata()
        ctx = {
            "hubs": meta["hubs"], "export_logs": meta["export_logs"],
            "start_date": start_date, "end_date": end_date, "selected_hub_id": hub_id,
            "sales_rows": [], "workload_rows": [], "delivery_rows": [],
        }
    return render_template("management_reports.html", **ctx)


@report_bp.route("/export", methods=["POST"])
@require_roles("MANAGER")
def export_report_csv():
    try:
        csv_data, filename = report_ctrl.export_csv(
            manager_id=session["user_id"],
            report_type=request.form.get("report_type", "SALES"),
            start_date=request.form.get("start_date", ""),
            end_date=request.form.get("end_date", ""),
            hub_id=request.form.get("hub_id", type=int),
        )
        return Response(csv_data, mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={filename}"})
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("report_bp.report_dashboard"))
