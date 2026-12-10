# Source_Code/da/delivery_da.py
from datetime import date
from typing import Any, Dict, List, Optional
from common.db import get_connection, transaction_immediate
from domain.delivery_models import CODSettlementResult, DeliveryValidationService


class DeliveryDA:
    def get_shipper_summary(self, shipper_id: int) -> Optional[Dict[str, Any]]:
        conn = get_connection()
        try:
            row = conn.execute(
                """
                SELECT s.staff_id AS shipper_id, sa.full_name, sa.hub_id,
                       s.vehicle_plate, s.current_cod_holding, s.availability_status AS status
                FROM shipper s
                INNER JOIN staff_account sa ON sa.staff_id = s.staff_id
                WHERE s.staff_id = ?
                """,
                (shipper_id,),
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_ready_unassigned_tasks(self) -> List[Dict[str, Any]]:
        conn = get_connection()
        try:
            rows = conn.execute(
                """
                SELECT dt.task_id, dt.order_id, dt.task_status,
                       o.hub_id, h.hub_name, o.total_amount AS grand_total,
                       da.street_address, pt.method AS payment_method
                FROM delivery_task dt
                INNER JOIN orders o ON o.order_id = dt.order_id
                INNER JOIN cloud_kitchen_hub h ON h.hub_id = o.hub_id
                INNER JOIN delivery_address da ON da.address_id = o.address_id
                INNER JOIN payment_transaction pt ON pt.order_id = o.order_id
                WHERE dt.shipper_id IS NULL AND o.order_state = 'ReadyForPickup'
                ORDER BY dt.task_id ASC
                """
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def list_shipper_active_tasks(self, shipper_id: int) -> List[Dict[str, Any]]:
        conn = get_connection()
        try:
            rows = conn.execute(
                """
                SELECT dt.task_id, dt.order_id, dt.task_status,
                       o.hub_id, h.hub_name, o.total_amount AS grand_total,
                       o.order_state AS order_status, da.street_address, pt.method AS payment_method
                FROM delivery_task dt
                INNER JOIN orders o ON o.order_id = dt.order_id
                INNER JOIN cloud_kitchen_hub h ON h.hub_id = o.hub_id
                INNER JOIN delivery_address da ON da.address_id = o.address_id
                INNER JOIN payment_transaction pt ON pt.order_id = o.order_id
                WHERE dt.shipper_id = ? AND dt.task_status = 'OutForDelivery'
                ORDER BY dt.task_id ASC
                """,
                (shipper_id,),
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def list_recent_settlements(self, shipper_id: int) -> List[Dict[str, Any]]:
        conn = get_connection()
        try:
            rows = conn.execute(
                """
                SELECT settlement_id, shift_date, expected_cash AS expected_cod_amount,
                       handed_over_cash AS handed_over_amount, discrepancy_amount,
                       status AS settlement_status, settled_at
                FROM cod_settlement WHERE shipper_id = ?
                ORDER BY settlement_id DESC LIMIT 10
                """,
                (shipper_id,),
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def claim_and_pickup_atomic(self, task_id: int, shipper_id: int) -> int:
        with transaction_immediate() as conn:
            updated = conn.execute(
                "UPDATE delivery_task SET shipper_id = ?, task_status = 'OutForDelivery', picked_up_at = datetime('now') WHERE task_id = ? AND shipper_id IS NULL",
                (shipper_id, task_id),
            )
            if updated.rowcount == 0:
                raise ValueError("Delivery task has already been claimed by another shipper.")
            order_id = int(conn.execute("SELECT order_id FROM delivery_task WHERE task_id = ?", (task_id,)).fetchone()["order_id"])
            if conn.execute("UPDATE orders SET order_state = 'OutForDelivery', updated_at = datetime('now') WHERE order_id = ? AND order_state = 'ReadyForPickup'", (order_id,)).rowcount == 0:
                raise ValueError("Order is not in ReadyForPickup state.")
            return order_id

    def complete_delivery_atomic(self, task_id: int, shipper_id: int, cod_collected: int) -> int:
        with transaction_immediate() as conn:
            row = conn.execute(
                """
                SELECT dt.order_id, o.total_amount AS grand_total, pt.method AS payment_method
                FROM delivery_task dt
                INNER JOIN orders o ON o.order_id = dt.order_id
                INNER JOIN payment_transaction pt ON pt.order_id = o.order_id
                WHERE dt.task_id = ? AND dt.shipper_id = ? AND dt.task_status = 'OutForDelivery'
                """,
                (task_id, shipper_id),
            ).fetchone()
            if not row:
                raise ValueError("Active delivery task not found for this shipper.")
            DeliveryValidationService.validate_cod_collection(row["payment_method"], int(row["grand_total"]), cod_collected)
            order_id = int(row["order_id"])
            conn.execute("UPDATE delivery_task SET task_status = 'Delivered', cod_collected = ?, completed_at = datetime('now') WHERE task_id = ?", (cod_collected, task_id))
            conn.execute("UPDATE orders SET order_state = 'Delivered', updated_at = datetime('now') WHERE order_id = ?", (order_id,))
            if row["payment_method"].upper() == "COD":
                conn.execute("UPDATE payment_transaction SET payment_status = 'Paid', paid_at = datetime('now') WHERE order_id = ?", (order_id,))
                conn.execute("UPDATE shipper SET current_cod_holding = current_cod_holding + ? WHERE staff_id = ?", (cod_collected, shipper_id))
            return order_id

    def fail_delivery_atomic(self, task_id: int, shipper_id: int, failure_reason: str, proof_photo: str) -> int:
        DeliveryValidationService.validate_failure_report(failure_reason, proof_photo)
        with transaction_immediate() as conn:
            row = conn.execute("SELECT order_id FROM delivery_task WHERE task_id = ? AND shipper_id = ? AND task_status = 'OutForDelivery'", (task_id, shipper_id)).fetchone()
            if not row:
                raise ValueError("Active delivery task not found for this shipper.")
            order_id = int(row["order_id"])
            conn.execute("UPDATE delivery_task SET task_status = 'DeliveryFailed', failure_reason = ?, proof_photo = ?, completed_at = datetime('now') WHERE task_id = ?", (failure_reason.strip(), proof_photo.strip(), task_id))
            conn.execute("UPDATE orders SET order_state = 'DeliveryFailed', updated_at = datetime('now') WHERE order_id = ?", (order_id,))
            conn.execute("UPDATE payment_transaction SET payment_status = 'Voided' WHERE order_id = ? AND payment_status = 'PendingCOD'", (order_id,))
            return order_id

    def settle_cod_shift_atomic(self, shipper_id: int, hub_id: int, handed_over_amount: int) -> CODSettlementResult:
        with transaction_immediate() as conn:
            shipper = conn.execute("SELECT current_cod_holding FROM shipper WHERE staff_id = ?", (shipper_id,)).fetchone()
            if not shipper:
                raise ValueError("Shipper account was not found.")
            result = DeliveryValidationService.evaluate_cod_settlement(shipper_id, hub_id, int(shipper["current_cod_holding"]), handed_over_amount)
            db_status = "SETTLED" if result.discrepancy_amount == 0 else "DISCREPANCY_FLAGGED"
            conn.execute(
                """
                INSERT INTO cod_settlement (shipper_id, verified_by_staff_id, shift_date, expected_cash, handed_over_cash, discrepancy_amount, status)
                VALUES (?, 6, ?, ?, ?, ?, ?)
                """,
                (result.shipper_id, date.today().isoformat(), result.expected_cod_amount, result.handed_over_amount, result.discrepancy_amount, db_status),
            )
            conn.execute("UPDATE shipper SET current_cod_holding = 0 WHERE staff_id = ?", (shipper_id,))
            return result
