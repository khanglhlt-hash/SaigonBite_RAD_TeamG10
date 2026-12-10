# Source_Code/da/catalog_da.py
from typing import Any, Dict, List, Optional
from common.db import get_connection, transaction_immediate
from domain.catalog_models import MenuItem, VirtualBrand


class CatalogDA:
    def list_brands(self, include_archived: bool = True) -> List[Dict[str, Any]]:
        query = """
            SELECT brand_id, name_vi, name_en, description_vi, description_en,
                   status, (CASE WHEN status = 'ARCHIVED' THEN 1 ELSE 0 END) AS is_archived
            FROM virtual_brand
        """
        if not include_archived:
            query += " WHERE status = 'ACTIVE'"
        query += " ORDER BY is_archived ASC, brand_id ASC"
        conn = get_connection()
        try:
            return [dict(row) for row in conn.execute(query).fetchall()]
        finally:
            conn.close()

    def create_brand(self, brand: VirtualBrand) -> int:
        brand.validate()
        with transaction_immediate() as conn:
            cur = conn.execute(
                "INSERT INTO virtual_brand (name_vi, name_en, description_vi, description_en, status) VALUES (?, ?, ?, ?, 'ACTIVE')",
                (brand.name_vi.strip(), brand.name_en.strip(), brand.description_vi.strip(), brand.description_en.strip()),
            )
            return int(cur.lastrowid)

    def update_brand(self, brand: VirtualBrand) -> None:
        brand.validate()
        if brand.brand_id is None:
            raise ValueError("Brand ID is required for update.")
        with transaction_immediate() as conn:
            conn.execute(
                "UPDATE virtual_brand SET name_vi = ?, name_en = ?, description_vi = ?, description_en = ? WHERE brand_id = ?",
                (brand.name_vi.strip(), brand.name_en.strip(), brand.description_vi.strip(), brand.description_en.strip(), brand.brand_id),
            )

    def archive_brand(self, brand_id: int) -> None:
        with transaction_immediate() as conn:
            conn.execute("UPDATE virtual_brand SET status = 'ARCHIVED' WHERE brand_id = ?", (brand_id,))
            conn.execute("UPDATE menu_item SET status = 'ARCHIVED' WHERE brand_id = ?", (brand_id,))
            conn.execute("UPDATE hub_menu_availability SET is_available = 0 WHERE item_id IN (SELECT item_id FROM menu_item WHERE brand_id = ?)", (brand_id,))

    def list_menu_items(self, brand_id: Optional[int] = None, include_archived: bool = True) -> List[Dict[str, Any]]:
        conditions, params = [], []
        if brand_id is not None:
            conditions.append("m.brand_id = ?")
            params.append(brand_id)
        if not include_archived:
            conditions.append("m.status = 'ACTIVE'")
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        query = f"""
            SELECT m.item_id, m.brand_id, b.name_en AS brand_name_en,
                   m.name_vi, m.name_en, m.description_vi, m.description_en,
                   m.unit_price, m.category, m.status,
                   (CASE WHEN m.status = 'ARCHIVED' THEN 1 ELSE 0 END) AS is_archived
            FROM menu_item m
            INNER JOIN virtual_brand b ON b.brand_id = m.brand_id
            {where_clause}
            ORDER BY is_archived ASC, m.brand_id ASC, m.item_id ASC
        """
        conn = get_connection()
        try:
            return [dict(row) for row in conn.execute(query, params).fetchall()]
        finally:
            conn.close()

    def create_menu_item(self, item: MenuItem) -> int:
        item.validate()
        with transaction_immediate() as conn:
            cur = conn.execute(
                "INSERT INTO menu_item (brand_id, name_vi, name_en, description_vi, description_en, unit_price, category, status) VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVE')",
                (item.brand_id, item.name_vi.strip(), item.name_en.strip(), item.description_vi.strip(), item.description_en.strip(), item.unit_price, item.category.strip()),
            )
            item_id = int(cur.lastrowid)
            for hub in conn.execute("SELECT hub_id FROM cloud_kitchen_hub WHERE status = 'ACTIVE'").fetchall():
                conn.execute("INSERT OR IGNORE INTO hub_menu_availability (hub_id, item_id, is_available, stock_qty) VALUES (?, ?, 1, 50)", (hub["hub_id"], item_id))
            return item_id

    def update_menu_item(self, item: MenuItem) -> None:
        item.validate()
        if item.item_id is None:
            raise ValueError("Menu item ID is required for update.")
        with transaction_immediate() as conn:
            conn.execute(
                "UPDATE menu_item SET brand_id = ?, name_vi = ?, name_en = ?, description_vi = ?, description_en = ?, unit_price = ?, category = ? WHERE item_id = ?",
                (item.brand_id, item.name_vi.strip(), item.name_en.strip(), item.description_vi.strip(), item.description_en.strip(), item.unit_price, item.category.strip(), item.item_id),
            )

    def archive_menu_item(self, item_id: int) -> None:
        with transaction_immediate() as conn:
            conn.execute("UPDATE menu_item SET status = 'ARCHIVED' WHERE item_id = ?", (item_id,))
            conn.execute("UPDATE hub_menu_availability SET is_available = 0 WHERE item_id = ?", (item_id,))
