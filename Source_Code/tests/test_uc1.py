# Source_Code/tests/test_uc1.py | Author: Nguyen Duy Khang (524H0017)
import os, sys, subprocess
from controller.customer_controller import CustomerController
from common.db import get_connection
from domain.models import haversine_km

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _reset_db():
    subprocess.run([sys.executable, os.path.join(ROOT, "Database_SQL", "reset_db.py")], check=True)


def test_uc1_local_register_and_otp_lockout():
    _reset_db()
    ctrl = CustomerController()
    ok, msg, cid = ctrl.register_local_customer("Test Local", "0988111222", "local_test@vn.com", "secret123")
    assert ok and cid is not None
    # Wrong OTP 3 times -> lockout
    assert not ctrl.verify_local_otp("0988111222", "000000")[0]
    assert not ctrl.verify_local_otp("0988111222", "111111")[0]
    ok3, msg3, _ = ctrl.verify_local_otp("0988111222", "222222")
    assert not ok3


def test_uc1_tourist_register_and_duplicate_blocked():
    _reset_db()
    ctrl = CustomerController()
    ok, _, cid = ctrl.register_foreign_tourist("Alice Smith", "UK554433", "UK", "alice@uk.com", "secret123")
    assert ok and cid is not None
    ok_dup, _, _ = ctrl.register_foreign_tourist("Alice 2", "UK554433", "UK", "alice2@uk.com", "secret123")
    assert not ok_dup


def test_uc1_address_hard_delete_vs_soft_archive():
    _reset_db()
    ctrl = CustomerController()
    # Address #1 is referenced by seed orders -> must Soft-Archive
    ok1, msg1 = ctrl.delete_or_archive_address(1, 1)
    assert ok1 and "Soft-Archived" in msg1
    # Newly created unused address -> must Hard-Delete
    ok_c, msg_c = ctrl.create_delivery_address(1, "Temp", "10 Le Loi", 10.7731, 106.7020, None, None, None, False)
    assert ok_c and "thanh cong" in msg_c
    conn = get_connection()
    new_id = conn.execute("SELECT MAX(address_id) FROM delivery_address").fetchone()[0]
    conn.close()
    ok2, msg2 = ctrl.delete_or_archive_address(new_id, 1)
    assert ok2 and "Hard Deleted" in msg2


def test_uc1_haversine_out_of_zone_boundary():
    d = haversine_km(10.7731, 106.7012, 10.8406, 106.7012)
    assert d > 7.0
