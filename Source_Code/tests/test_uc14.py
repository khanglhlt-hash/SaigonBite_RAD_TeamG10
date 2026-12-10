# Source_Code/tests/test_uc14.py | Author: Nguyen Phan Anh Tuan (524H0135)
import os, sys, subprocess
import pytest
from controller.catalog_controller import CatalogController
from common.db import get_connection

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _reset_db():
    subprocess.run([sys.executable, os.path.join(ROOT, "Database_SQL", "reset_db.py")], check=True)


def test_uc14_create_brand_and_menu_item_auto_seeds_hubs():
    _reset_db()
    ctrl = CatalogController()
    msg_b = ctrl.save_brand(None, "Bún Bò Huế Xưa", "Hue Beef Noodle", "Mô tả VI", "Desc EN")
    assert "created" in msg_b
    msg_i = ctrl.save_menu_item(None, 1, "Phở Tái Gầu", "Rare & Fatty Brisket Pho", "", "", 72000, "Main")
    assert "created" in msg_i
    conn = get_connection()
    cnt = conn.execute("SELECT COUNT(*) FROM hub_menu_availability WHERE item_id = (SELECT MAX(item_id) FROM menu_item)").fetchone()[0]
    conn.close()
    assert cnt == 3


def test_uc14_rejects_non_positive_price_or_missing_bilingual():
    _reset_db()
    ctrl = CatalogController()
    with pytest.raises(ValueError):
        ctrl.save_menu_item(None, 1, "Món lỗi", "Bad Dish", "", "", 0, "Main")
    with pytest.raises(ValueError):
        ctrl.save_brand(None, "Thiếu tiếng Anh", "", "", "")


def test_uc14_soft_archive_preserves_order_history():
    _reset_db()
    ctrl = CatalogController()
    ctrl.archive_menu_item(1)
    conn = get_connection()
    st = conn.execute("SELECT status FROM menu_item WHERE item_id=1").fetchone()["status"]
    av = conn.execute("SELECT SUM(is_available) FROM hub_menu_availability WHERE item_id=1").fetchone()[0]
    hist = conn.execute("SELECT COUNT(*) FROM order_line_item WHERE item_id=1").fetchone()[0]
    conn.close()
    assert st == "ARCHIVED" and av == 0 and hist > 0


def test_uc14_archive_brand_cascades_items():
    _reset_db()
    ctrl = CatalogController()
    ctrl.archive_brand(2)
    conn = get_connection()
    active_items = conn.execute("SELECT COUNT(*) FROM menu_item WHERE brand_id=2 AND status='ACTIVE'").fetchone()[0]
    conn.close()
    assert active_items == 0
