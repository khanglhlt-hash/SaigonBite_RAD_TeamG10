# Source_Code/da/customer_da.py
# Author: Nguyen Duy Khang (524H0017)
from common.db import get_connection, transaction_immediate


class CustomerDA:
    def check_duplicate_credentials(self, phone=None, email=None, passport_no=None):
        conn = get_connection()
        try:
            if email:
                row = conn.execute("SELECT 1 FROM customer WHERE LOWER(email) = LOWER(?)", (email,)).fetchone()
                if row:
                    return True, "Email da ton tai trong he thong."
            if phone:
                row = conn.execute("SELECT 1 FROM local_customer WHERE phone = ?", (phone,)).fetchone()
                if row:
                    return True, "So dien thoai da duoc dang ky."
            if passport_no:
                row = conn.execute("SELECT 1 FROM foreign_tourist WHERE passport_no = ?", (passport_no,)).fetchone()
                if row:
                    return True, "So ho chieu da duoc dang ky."
            return False, ""
        finally:
            conn.close()

    def insert_local_customer(self, full_name, email, phone, password_hash):
        with transaction_immediate() as conn:
            cur = conn.execute(
                """INSERT INTO customer (customer_type, full_name, email, password_hash, language_pref, status)
                   VALUES ('LOCAL', ?, ?, ?, 'VI', 'ACTIVE')""",
                (full_name, email, password_hash),
            )
            cid = cur.lastrowid
            conn.execute(
                "INSERT INTO local_customer (customer_id, phone, is_verified) VALUES (?, ?, 0)",
                (cid, phone),
            )
            return cid

    def mark_local_verified(self, phone):
        with transaction_immediate() as conn:
            conn.execute("UPDATE local_customer SET is_verified = 1 WHERE phone = ?", (phone,))
            row = conn.execute(
                """SELECT c.customer_id, c.full_name, c.language_pref
                   FROM customer c JOIN local_customer l ON c.customer_id = l.customer_id
                   WHERE l.phone = ?""",
                (phone,),
            ).fetchone()
            return dict(row) if row else None

    def insert_foreign_tourist(self, full_name, email, passport_no, nationality, password_hash):
        with transaction_immediate() as conn:
            cur = conn.execute(
                """INSERT INTO customer (customer_type, full_name, email, password_hash, language_pref, status)
                   VALUES ('TOURIST', ?, ?, ?, 'EN', 'ACTIVE')""",
                (full_name, email, password_hash),
            )
            cid = cur.lastrowid
            conn.execute(
                "INSERT INTO foreign_tourist (customer_id, passport_no, nationality) VALUES (?, ?, ?)",
                (cid, passport_no, nationality),
            )
            return cid

    def find_customer_with_addresses(self, customer_id):
        conn = get_connection()
        try:
            cust = conn.execute(
                "SELECT * FROM customer WHERE customer_id = ?", (customer_id,)
            ).fetchone()
            addrs = conn.execute(
                """SELECT * FROM delivery_address
                   WHERE customer_id = ? AND status = 'ACTIVE'
                   ORDER BY is_default DESC, address_id DESC""",
                (customer_id,),
            ).fetchall()
            return (dict(cust) if cust else None), [dict(a) for a in addrs]
        finally:
            conn.close()

    def find_active_hubs(self):
        conn = get_connection()
        try:
            rows = conn.execute(
                "SELECT hub_id, hub_name, lat, lng, max_radius_km FROM cloud_kitchen_hub WHERE status = 'ACTIVE'"
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def insert_address(self, customer_id, label, street, lat, lng,
                       hotel_name, room_number, delivery_note, is_default):
        with transaction_immediate() as conn:
            if is_default:
                conn.execute(
                    "UPDATE delivery_address SET is_default = 0 WHERE customer_id = ?",
                    (customer_id,),
                )
            cur = conn.execute(
                """INSERT INTO delivery_address
                   (customer_id, label, street_address, lat, lng, hotel_name, room_number, delivery_note, is_default, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE')""",
                (customer_id, label, street, lat, lng, hotel_name, room_number, delivery_note, is_default),
            )
            return cur.lastrowid

    def update_address(self, address_id, customer_id, label, street, lat, lng,
                       hotel_name, room_number, delivery_note, is_default):
        with transaction_immediate() as conn:
            if is_default:
                conn.execute(
                    "UPDATE delivery_address SET is_default = 0 WHERE customer_id = ?",
                    (customer_id,),
                )
            conn.execute(
                """UPDATE delivery_address
                   SET label = ?, street_address = ?, lat = ?, lng = ?,
                       hotel_name = ?, room_number = ?, delivery_note = ?, is_default = ?
                   WHERE address_id = ? AND customer_id = ?""",
                (label, street, lat, lng, hotel_name, room_number, delivery_note, is_default, address_id, customer_id),
            )

    def delete_or_archive_address(self, address_id, customer_id):
        """Hard delete neu chua co don hang; Soft-Archive neu da tung gan don."""
        with transaction_immediate() as conn:
            ref = conn.execute(
                "SELECT 1 FROM orders WHERE address_id = ? LIMIT 1", (address_id,)
            ).fetchone()
            if ref:
                conn.execute(
                    "UPDATE delivery_address SET status = 'ARCHIVED', is_default = 0 WHERE address_id = ? AND customer_id = ?",
                    (address_id, customer_id),
                )
                return "ARCHIVED"
            conn.execute(
                "DELETE FROM delivery_address WHERE address_id = ? AND customer_id = ?",
                (address_id, customer_id),
            )
            return "DELETED"