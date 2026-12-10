# Database_SQL/reset_db.py
# Author: Nguyen Duy Khang (524H0017)
import os
import sqlite3
import sys
import random
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "saigonbite.db")


def run_sql_file(conn, filename):
    with open(os.path.join(BASE_DIR, filename), "r", encoding="utf-8") as f:
        conn.executescript(f.read())


def seed_dynamic_orders(conn):
    cur = conn.cursor()

    # 10 Placed orders (for UC8 Kitchen queue)
    for i in range(10):
        hub_id = 1 if i < 5 else 2
        cur.execute("""
            INSERT INTO orders (customer_id, hub_id, address_id, distance_km, subtotal, delivery_fee, total_amount, order_state)
            VALUES (1, ?, 1, 1.5, 100000, 15000, 115000, 'Placed')
        """, (hub_id,))
        oid = cur.lastrowid
        cur.execute("INSERT INTO order_line_item (order_id, item_id, quantity, unit_price_at_order) VALUES (?, 1, 1, 65000)", (oid,))
        cur.execute("INSERT INTO order_line_item (order_id, item_id, quantity, unit_price_at_order) VALUES (?, 5, 1, 35000)", (oid,))
        cur.execute("INSERT INTO payment_transaction (order_id, method, amount, payment_status) VALUES (?, 'COD', 115000, 'PendingCOD')", (oid,))

    # 5 ReadyForPickup orders + DeliveryTask with shipper_id IS NULL (for UC10)
    for i in range(5):
        hub_id = 1 if i < 3 else 2
        cur.execute("""
            INSERT INTO orders (customer_id, hub_id, address_id, distance_km, subtotal, delivery_fee, total_amount, order_state)
            VALUES (2, ?, 3, 3.2, 85000, 22500, 107500, 'ReadyForPickup')
        """, (hub_id,))
        oid = cur.lastrowid
        cur.execute("INSERT INTO order_line_item (order_id, item_id, quantity, unit_price_at_order, is_prepared) VALUES (?, 3, 1, 85000, 1)", (oid,))
        cur.execute("INSERT INTO payment_transaction (order_id, method, amount, payment_status) VALUES (?, 'COD', 107500, 'PendingCOD')", (oid,))
        cur.execute("INSERT INTO delivery_task (order_id, shipper_id, task_status) VALUES (?, NULL, 'PendingPickup')", (oid,))

    # 60 historical Delivered / DeliveryFailed orders across last 30 days (for UC16 Reports)
    now = datetime.now()
    for i in range(60):
        days_ago = random.randint(0, 29)
        dt_str = (now - timedelta(days=days_ago)).strftime("%Y-%m-%d %H:%M:%S")
        hub_id = random.choice([1, 2, 3])
        shipper_id = 3 if hub_id == 1 else 4
        item_id = random.randint(1, 12)
        state = "DeliveryFailed" if i % 10 == 0 else "Delivered"

        cur.execute("SELECT unit_price FROM menu_item WHERE item_id = ?", (item_id,))
        price = cur.fetchone()[0]
        total = price + 15000

        cur.execute("""
            INSERT INTO orders (customer_id, hub_id, address_id, distance_km, subtotal, delivery_fee, total_amount, order_state, created_at, updated_at)
            VALUES (1, ?, 1, 1.5, ?, 15000, ?, ?, ?, ?)
        """, (hub_id, price, total, state, dt_str, dt_str))
        oid = cur.lastrowid
        cur.execute("INSERT INTO order_line_item (order_id, item_id, quantity, unit_price_at_order, is_prepared) VALUES (?, ?, 1, ?, 1)", (oid, item_id, price))
        pay_status = "Paid" if state == "Delivered" else "Voided"
        cur.execute("INSERT INTO payment_transaction (order_id, method, amount, payment_status, paid_at) VALUES (?, 'COD', ?, ?, ?)", (oid, total, pay_status, dt_str))
        cur.execute("""
            INSERT INTO delivery_task (order_id, shipper_id, task_status, picked_up_at, completed_at, cod_collected, failure_reason)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (oid, shipper_id, state, dt_str, dt_str, total if state == "Delivered" else 0, "Customer unreachable" if state == "DeliveryFailed" else None))

    conn.commit()


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    run_sql_file(conn, "schema.sql")
    run_sql_file(conn, "seed.sql")
    seed_dynamic_orders(conn)
    if "--busy" in sys.argv:
        run_sql_file(conn, "seed_busy_hub.sql")
        print("Loaded seed_busy_hub.sql (Hub 1 now has exact 25/25 active orders).")
    conn.close()
    print(f"Database reset successfully at: {DB_PATH}")


if __name__ == "__main__":
    main()