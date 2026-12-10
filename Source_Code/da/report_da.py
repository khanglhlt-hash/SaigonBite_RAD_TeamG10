# Source_Code/da/report_da.py
from typing import Any, Dict, List
from common.db import get_connection, transaction_immediate
from domain.report_models import ReportExportLog, ReportFilter

REPORT_CATEGORY_MAP = {
    "SALES": "SALES",
    "WORKLOAD": "HUB_WORKLOAD",
    "HUB_WORKLOAD": "HUB_WORKLOAD",
    "DELIVERY": "DELIVERY_COD",
    "DELIVERY_COD": "DELIVERY_COD",
}


class ReportDA:
    def list_hubs(self) -> List[Dict[str, Any]]:
        conn = get_connection()
        try:
            return [dict(r) for r in conn.execute("SELECT hub_id, hub_name FROM cloud_kitchen_hub ORDER BY hub_id ASC").fetchall()]
        finally:
            conn.close()

    def get_sales_by_brand_and_hub(self, report_filter: ReportFilter) -> List[Dict[str, Any]]:
        report_filter.validate()
        params: List[Any] = [report_filter.start_date, report_filter.end_date]
        hub_clause = "AND o.hub_id = ?" if report_filter.hub_id is not None else ""
        if report_filter.hub_id is not None:
            params.append(report_filter.hub_id)
        query = f"""
            SELECT h.hub_name, b.name_en AS brand_name,
                   COUNT(DISTINCT o.order_id) AS order_count,
                   SUM(oli.quantity) AS items_sold,
                   SUM(oli.quantity * oli.unit_price_at_order) AS gross_food_revenue
            FROM orders o
            INNER JOIN cloud_kitchen_hub h ON h.hub_id = o.hub_id
            INNER JOIN order_line_item oli ON oli.order_id = o.order_id
            INNER JOIN menu_item m ON m.item_id = oli.item_id
            INNER JOIN virtual_brand b ON b.brand_id = m.brand_id
            WHERE DATE(o.created_at) BETWEEN DATE(?) AND DATE(?)
              AND o.order_state NOT IN ('Cancelled', 'Rejected', 'Refunded')
              {hub_clause}
            GROUP BY h.hub_id, b.brand_id
            ORDER BY gross_food_revenue DESC
        """
        conn = get_connection()
        try:
            return [dict(r) for r in conn.execute(query, params).fetchall()]
        finally:
            conn.close()

    def get_hub_workload_utilization(self, report_filter: ReportFilter) -> List[Dict[str, Any]]:
        report_filter.validate()
        params: List[Any] = [report_filter.start_date, report_filter.end_date]
        hub_clause = "AND h.hub_id = ?" if report_filter.hub_id is not None else ""
        if report_filter.hub_id is not None:
            params.append(report_filter.hub_id)
        query = f"""
            SELECT h.hub_name, h.max_active_orders,
                   COUNT(o.order_id) AS total_orders,
                   SUM(CASE WHEN o.order_state IN ('Placed', 'Confirmed', 'Preparing') THEN 1 ELSE 0 END) AS current_active_orders,
                   SUM(CASE WHEN o.quiet_discount > 0 THEN 1 ELSE 0 END) AS quiet_hub_orders,
                   ROUND(100.0 * SUM(CASE WHEN o.order_state IN ('Placed', 'Confirmed', 'Preparing') THEN 1 ELSE 0 END) / h.max_active_orders, 1) AS active_utilization_pct
            FROM cloud_kitchen_hub h
            LEFT JOIN orders o ON o.hub_id = h.hub_id AND DATE(o.created_at) BETWEEN DATE(?) AND DATE(?)
            WHERE h.status = 'ACTIVE' {hub_clause}
            GROUP BY h.hub_id
            ORDER BY active_utilization_pct DESC
        """
        conn = get_connection()
        try:
            return [dict(r) for r in conn.execute(query, params).fetchall()]
        finally:
            conn.close()

    def get_shipper_delivery_performance(self, report_filter: ReportFilter) -> List[Dict[str, Any]]:
        report_filter.validate()
        params: List[Any] = [report_filter.start_date, report_filter.end_date]
        hub_clause = "AND o.hub_id = ?" if report_filter.hub_id is not None else ""
        if report_filter.hub_id is not None:
            params.append(report_filter.hub_id)
        query = f"""
            SELECT s.staff_id AS shipper_id, sa.full_name AS shipper_name,
                   COUNT(dt.task_id) AS total_tasks,
                   SUM(CASE WHEN dt.task_status = 'Delivered' THEN 1 ELSE 0 END) AS delivered_count,
                   SUM(CASE WHEN dt.task_status = 'DeliveryFailed' THEN 1 ELSE 0 END) AS failed_count,
                   COALESCE(SUM(dt.cod_collected), 0) AS total_cod_collected,
                   s.current_cod_holding AS unsettled_cod_balance,
                   ROUND(CASE WHEN COUNT(dt.task_id) = 0 THEN 0.0 ELSE 100.0 * SUM(CASE WHEN dt.task_status = 'Delivered' THEN 1 ELSE 0 END) / COUNT(dt.task_id) END, 1) AS success_rate_pct
            FROM shipper s
            INNER JOIN staff_account sa ON sa.staff_id = s.staff_id
            LEFT JOIN delivery_task dt ON dt.shipper_id = s.staff_id
            LEFT JOIN orders o ON o.order_id = dt.order_id AND DATE(o.created_at) BETWEEN DATE(?) AND DATE(?)
            WHERE (dt.task_id IS NULL OR o.order_id IS NOT NULL) {hub_clause}
            GROUP BY s.staff_id
            ORDER BY delivered_count DESC
        """
        conn = get_connection()
        try:
            return [dict(r) for r in conn.execute(query, params).fetchall()]
        finally:
            conn.close()

    def log_report_export(self, log_entry: ReportExportLog) -> int:
        log_entry.validate()
        db_cat = REPORT_CATEGORY_MAP[log_entry.report_type.upper()]
        with transaction_immediate() as conn:
            cur = conn.execute(
                "INSERT INTO report_export_log (manager_id, report_category, date_from, date_to, format) VALUES (?, ?, ?, ?, ?)",
                (log_entry.manager_id, db_cat, log_entry.start_date, log_entry.end_date, log_entry.export_format.upper()),
            )
            return int(cur.lastrowid)

    def list_recent_export_logs(self) -> List[Dict[str, Any]]:
        conn = get_connection()
        try:
            rows = conn.execute(
                "SELECT log_id AS export_id, manager_id, report_category AS report_type, date_from AS start_date, date_to AS end_date, format AS export_format, exported_at FROM report_export_log ORDER BY log_id DESC LIMIT 10"
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()
