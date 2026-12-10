# Source_Code/da/order_da.py
from typing import Any, Dict, List, Optional
from common.db import get_connection, transaction_immediate
from domain.models import haversine_km
from domain.order_models import Order, Voucher


class BusyKitchenError(Exception):
    def __init__(self, message: str, suggested_hubs: List[Dict[str, Any]]):
        super().__init__(message)
        self.suggested_hubs = suggested_hubs


class OrderDA:
    def get_customer_addresses(self, customer_id: int, hub_lat: Optional[float] = None, hub_lng: Optional[float] = None) -> List[Dict[str, Any]]:
        conn = get_connection()
        try:
            rows = conn.execute(
                """
                SELECT address_id, label, street_address, lat, lng, hotel_name, room_number
                FROM delivery_address
                WHERE customer_id = ? AND status = 'ACTIVE'
                ORDER BY is_default DESC, address_id ASC
                """,
                (customer_id,),
            ).fetchall()
            result = []
            for row in rows:
                item = dict(row)
                item["distance_km"] = haversine_km(item["lat"], item["lng"], hub_lat, hub_lng) if (hub_lat and hub_lng) else 1.5
                result.append(item)
            return result
        finally:
            conn.close()

    def get_hub_load_summary(self, hub_id: int) -> Optional[Dict[str, Any]]:
        conn = get_connection()
        try:
            row = conn.execute(
                """
                SELECT h.hub_id, h.hub_name, h.lat, h.lng, h.max_active_orders,
                       COUNT(o.order_id) AS active_orders
                FROM cloud_kitchen_hub h
                LEFT JOIN orders o
                  ON o.hub_id = h.hub_id
                 AND o.order_state IN ('Placed', 'Confirmed', 'Preparing')
                WHERE h.hub_id = ? AND h.status = 'ACTIVE'
                GROUP BY h.hub_id
                """,
                (hub_id,),
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_hubs_with_load(self) -> List[Dict[str, Any]]:
        conn = get_connection()
        try:
            rows = conn.execute(
                """
                SELECT h.hub_id, h.hub_name, h.lat, h.lng, h.max_active_orders,
                       COUNT(o.order_id) AS active_orders
                FROM cloud_kitchen_hub h
                LEFT JOIN orders o
                  ON o.hub_id = h.hub_id
                 AND o.order_state IN ('Placed', 'Confirmed', 'Preparing')
                WHERE h.status = 'ACTIVE'
                GROUP BY h.hub_id
                ORDER BY h.hub_id ASC
                """
            ).fetchall()
            result = []
            for row in rows:
                item = dict(row)
                item["is_busy"] = item["active_orders"] >= item["max_active_orders"]
                item["is_quiet"] = item["active_orders"] < (item["max_active_orders"] * 0.5)
                result.append(item)
            return result
        finally:
            conn.close()

    def find_quiet_alternative_hubs(self, exclude_hub_id: int) -> List[Dict[str, Any]]:
        return [h for h in self.list_hubs_with_load() if h["hub_id"] != exclude_hub_id and h["is_quiet"]]

    def list_available_menu_items(self, hub_id: int) -> List[Dict[str, Any]]:
        conn = get_connection()
        try:
            rows = conn.execute(
                """
                SELECT m.item_id, m.brand_id,
                       b.name_en AS brand_name_en, b.name_vi AS brand_name_vi,
                       m.name_en, m.name_vi, m.unit_price, m.category
                FROM menu_item m
                INNER JOIN virtual_brand b ON b.brand_id = m.brand_id
                INNER JOIN hub_menu_availability hma ON hma.item_id = m.item_id
                WHERE hma.hub_id = ? AND hma.is_available = 1
                  AND m.status = 'ACTIVE' AND b.status = 'ACTIVE'
                ORDER BY b.brand_id ASC, m.item_id ASC
                """,
                (hub_id,),
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_active_voucher(self, code: str) -> Optional[Voucher]:
        cleaned = code.strip().upper()
        if not cleaned:
            return None
        conn = get_connection()
        try:
            row = conn.execute(
                """
                SELECT voucher_id, code, discount_type, discount_value,
                       min_order_amount, max_uses, used_count, status,
                       (CASE WHEN status = 'ACTIVE'
                              AND DATE('now') BETWEEN DATE(valid_from) AND DATE(valid_to)
                             THEN 1 ELSE 0 END) AS is_valid_now
                FROM voucher WHERE UPPER(code) = ?
                """,
                (cleaned,),
            ).fetchone()
            if not row:
                raise ValueError("Voucher code was not found.")
            return Voucher(
                voucher_id=row["voucher_id"], code=row["code"], discount_type=row["discount_type"],
                discount_value=row["discount_value"], min_order_amount=row["min_order_amount"],
                max_uses=row["max_uses"], used_count=row["used_count"], is_active=bool(row["is_valid_now"]),
            )
        finally:
            conn.close()

    def create_order_atomic(self, order: Order) -> int:
        raw_method = order.payment_method.upper()
        db_method = "INTL_CARD" if raw_method in ("STRIPE_CARD", "VNPAY_INTL", "INTL_CARD") else raw_method

        with transaction_immediate() as conn:
            hub_row = conn.execute(
                """
                SELECT h.max_active_orders, COUNT(o.order_id) AS active_orders
                FROM cloud_kitchen_hub h
                LEFT JOIN orders o ON o.hub_id = h.hub_id AND o.order_state IN ('Placed', 'Confirmed', 'Preparing')
                WHERE h.hub_id = ? AND h.status = 'ACTIVE'
                GROUP BY h.hub_id
                """,
                (order.hub_id,),
            ).fetchone()
            if not hub_row:
                raise ValueError("Selected hub does not exist or is inactive.")
            if hub_row["active_orders"] >= hub_row["max_active_orders"]:
                raise BusyKitchenError(
                    "Selected hub has reached maximum active order capacity.",
                    self.find_quiet_alternative_hubs(order.hub_id),
                )

            for line in order.items:
                avail = conn.execute(
                    """
                    SELECT hma.is_available, m.status
                    FROM hub_menu_availability hma
                    INNER JOIN menu_item m ON m.item_id = hma.item_id
                    WHERE hma.hub_id = ? AND hma.item_id = ?
                    """,
                    (order.hub_id, line.menu_item_id),
                ).fetchone()
                if not avail or not avail["is_available"] or avail["status"] != "ACTIVE":
                    raise ValueError(f"Item {line.item_name} is currently out of stock at this hub.")

            if order.voucher_id is not None:
                updated = conn.execute(
                    """
                    UPDATE voucher SET used_count = used_count + 1
                    WHERE voucher_id = ?
                      AND status = 'ACTIVE'
                      AND DATE('now') BETWEEN DATE(valid_from) AND DATE(valid_to)
                      AND used_count < max_uses
                    """,
                    (order.voucher_id,),
                )
                if updated.rowcount == 0:
                    raise ValueError("Voucher is no longer available.")

            cur = conn.execute(
                """
                INSERT INTO orders (
                    customer_id, hub_id, address_id, voucher_id, distance_km,
                    subtotal, delivery_fee, voucher_discount, quiet_discount, total_amount, order_state
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Placed')
                """,
                (
                    order.customer_id, order.hub_id, order.address_id, order.voucher_id,
                    order.distance_km, order.subtotal, order.delivery_fee,
                    order.voucher_discount, order.quiet_discount, order.grand_total,
                ),
            )
            order_id = int(cur.lastrowid)

            for line in order.items:
                conn.execute(
                    "INSERT INTO order_line_item (order_id, item_id, quantity, unit_price_at_order) VALUES (?, ?, ?, ?)",
                    (order_id, line.menu_item_id, line.quantity, line.unit_price),
                )

            pay_status = "PendingCOD" if db_method == "COD" else "Authorized"
            conn.execute(
                "INSERT INTO payment_transaction (order_id, method, amount, payment_status) VALUES (?, ?, ?, ?)",
                (order_id, db_method, order.grand_total, pay_status),
            )
            return order_id
