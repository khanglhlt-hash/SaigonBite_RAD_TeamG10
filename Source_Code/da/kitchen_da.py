# Source_Code/da/kitchen_da.py
# Author: Nguyen Duy Khang (524H0017)
from common.db import get_connection, transaction_immediate


class KitchenDA:
    def fetch_active_orders_by_hub(self, hub_id):
        """Lay hang doi don Placed, Confirmed, Preparing kem danh sach mon an."""
        conn = get_connection()
        try:
            orders = conn.execute(
                """SELECT o.order_id, o.order_state, o.total_amount, o.created_at,
                          c.full_name AS customer_name, p.method AS payment_method, p.payment_status
                   FROM orders o
                   JOIN customer c ON o.customer_id = c.customer_id
                   LEFT JOIN payment_transaction p ON o.order_id = p.order_id
                   WHERE o.hub_id = ? AND o.order_state IN ('Placed', 'Confirmed', 'Preparing')
                   ORDER BY o.created_at ASC""",
                (hub_id,),
            ).fetchall()

            result = []
            for o in orders:
                order_dict = dict(o)
                items = conn.execute(
                    """SELECT li.line_id, li.item_id, li.quantity, li.is_prepared,
                              mi.name_vi, mi.name_en, vb.name_vi AS brand_name
                       FROM order_line_item li
                       JOIN menu_item mi ON li.item_id = mi.item_id
                       JOIN virtual_brand vb ON mi.brand_id = vb.brand_id
                       WHERE li.order_id = ?""",
                    (order_dict["order_id"],),
                ).fetchall()
                order_dict["lines"] = [dict(i) for i in items]
                result.append(order_dict)
            return result
        finally:
            conn.close()

    def get_order_state(self, order_id, hub_id):
        conn = get_connection()
        try:
            row = conn.execute(
                "SELECT order_id, order_state FROM orders WHERE order_id = ? AND hub_id = ?",
                (order_id, hub_id),
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def update_order_state(self, order_id, new_state):
        with transaction_immediate() as conn:
            conn.execute(
                "UPDATE orders SET order_state = ?, updated_at = datetime('now') WHERE order_id = ?",
                (new_state, order_id),
            )

    def toggle_line_item_prepared(self, line_id, is_prepared):
        with transaction_immediate() as conn:
            conn.execute(
                "UPDATE order_line_item SET is_prepared = ? WHERE line_id = ?",
                (1 if is_prepared else 0, line_id),
            )

    def count_unprepared_items(self, order_id):
        conn = get_connection()
        try:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM order_line_item WHERE order_id = ? AND is_prepared = 0",
                (order_id,),
            ).fetchone()
            return row["cnt"]
        finally:
            conn.close()

    def mark_order_ready_and_create_task(self, order_id):
        """Chuyen ReadyForPickup va tao DeliveryTask voi shipper_id = NULL (D2)."""
        with transaction_immediate() as conn:
            conn.execute(
                "UPDATE orders SET order_state = 'ReadyForPickup', updated_at = datetime('now') WHERE order_id = ?",
                (order_id,),
            )
            cur = conn.execute(
                "INSERT INTO delivery_task (order_id, shipper_id, task_status) VALUES (?, NULL, 'PendingPickup')",
                (order_id,),
            )
            return cur.lastrowid

    def stock_out_and_reject_order(self, hub_id, item_id, order_id, reason):
        """UC #9 extend UC #8: Tat mon tai hub, chuyen don Rejected, hoan tien stub neu online."""
        with transaction_immediate() as conn:
            conn.execute(
                """UPDATE hub_menu_availability
                   SET is_available = 0, stock_qty = 0, updated_at = datetime('now')
                   WHERE hub_id = ? AND item_id = ?""",
                (hub_id, item_id),
            )
            conn.execute(
                """UPDATE orders
                   SET order_state = 'Rejected', rejection_reason = ?, updated_at = datetime('now')
                   WHERE order_id = ? AND hub_id = ?""",
                (reason, order_id, hub_id),
            )
            pay = conn.execute(
                "SELECT payment_id, payment_status FROM payment_transaction WHERE order_id = ?",
                (order_id,),
            ).fetchone()
            refunded = False
            if pay and pay["payment_status"] in ("Authorized", "Paid"):
                conn.execute(
                    "UPDATE payment_transaction SET payment_status = 'Refunded' WHERE payment_id = ?",
                    (pay["payment_id"],),
                )
                refunded = True
            elif pay and pay["payment_status"] == "PendingCOD":
                conn.execute(
                    "UPDATE payment_transaction SET payment_status = 'Voided' WHERE payment_id = ?",
                    (pay["payment_id"],),
                )
            return refunded