# Source_Code/tests/test_uc8.py | Author: Nguyen Duy Khang (524H0017)
import os, sys, subprocess
from controller.kitchen_controller import KitchenController
from common.db import get_connection

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _reset_db():
    subprocess.run([sys.executable, os.path.join(ROOT, "Database_SQL", "reset_db.py")], check=True)


def test_uc8_kds_queue_uses_lines_key_no_dict_items_clash():
    _reset_db()
    ctrl = KitchenController()
    queue = ctrl.get_hub_queue(1)
    assert len(queue) == 5
    assert "lines" in queue[0] and isinstance(queue[0]["lines"], list)


def test_uc8_full_state_flow_and_unprepared_guard():
    _reset_db()
    ctrl = KitchenController()
    order = ctrl.get_hub_queue(1)[0]
    oid = order["order_id"]
    assert ctrl.accept_order(oid, 1)[0]
    assert ctrl.start_preparation(oid, 1)[0]
    # Guard: cannot mark Ready while items are unprepared
    ok_early, _ = ctrl.mark_order_ready(oid, 1)
    assert not ok_early
    # Tick all items prepared -> ReadyForPickup creates DeliveryTask(shipper_id=NULL)
    for line in order["lines"]:
        ctrl.toggle_item_prepared(line["line_id"], 1)
    ok_ready, msg = ctrl.mark_order_ready(oid, 1)
    assert ok_ready
    conn = get_connection()
    task = conn.execute("SELECT shipper_id, task_status FROM delivery_task WHERE order_id = ?", (oid,)).fetchone()
    conn.close()
    assert task is not None and task["shipper_id"] is None and task["task_status"] == "PendingPickup"


def test_uc8_stock_out_extend_rejects_and_refunds_prepaid():
    _reset_db()
    ctrl = KitchenController()
    order = ctrl.get_hub_queue(1)[0]
    oid = order["order_id"]
    item_id = order["lines"][0]["item_id"]
    # Simulate pre-paid online order
    conn = get_connection()
    conn.execute("UPDATE payment_transaction SET method='MOMO', payment_status='Paid' WHERE order_id=?", (oid,))
    conn.commit()
    conn.close()
    ok, _ = ctrl.report_stock_out_and_reject(1, item_id, oid, "Out of beef")
    assert ok
    conn = get_connection()
    avail = conn.execute("SELECT is_available FROM hub_menu_availability WHERE hub_id=1 AND item_id=?", (item_id,)).fetchone()["is_available"]
    ostate = conn.execute("SELECT order_state FROM orders WHERE order_id=?", (oid,)).fetchone()["order_state"]
    pstate = conn.execute("SELECT payment_status FROM payment_transaction WHERE order_id=?", (oid,)).fetchone()["payment_status"]
    conn.close()
    assert avail == 0 and ostate == "Rejected" and pstate == "Refunded"


def test_uc8_blocks_accepting_cancelled_order():
    _reset_db()
    ctrl = KitchenController()
    oid = ctrl.get_hub_queue(1)[0]["order_id"]
    conn = get_connection()
    conn.execute("UPDATE orders SET order_state='Cancelled' WHERE order_id=?", (oid,))
    conn.commit()
    conn.close()
    ok, _ = ctrl.accept_order(oid, 1)
    assert not ok
