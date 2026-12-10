# Source_Code/controller/catalog_controller.py
# Author: Nguyen Phan Anh Tuan (524H0135) - Integrated by Team G10
from typing import Any, Dict, Optional
from da.catalog_da import CatalogDA
from domain.catalog_models import MenuItem, VirtualBrand


class CatalogController:
    def __init__(self):
        self.da = CatalogDA()

    def get_dashboard_data(self, brand_filter: Optional[int] = None) -> Dict[str, Any]:
        return {
            "brands": self.da.list_brands(include_archived=True),
            "items": self.da.list_menu_items(brand_id=brand_filter, include_archived=True),
            "selected_brand_id": brand_filter,
        }

    def save_brand(self, brand_id: Optional[int], name_vi: str, name_en: str, desc_vi: str, desc_en: str) -> str:
        brand = VirtualBrand(brand_id=brand_id, name_vi=name_vi, name_en=name_en, description_vi=desc_vi, description_en=desc_en)
        if brand_id:
            self.da.update_brand(brand)
            return f"Virtual brand #{brand_id} updated successfully."
        new_id = self.da.create_brand(brand)
        return f"Virtual brand #{new_id} created successfully."

    def archive_brand(self, brand_id: int) -> str:
        self.da.archive_brand(brand_id)
        return f"Virtual brand #{brand_id} archived without deleting order history."

    def save_menu_item(
        self, item_id: Optional[int], brand_id: int, name_vi: str, name_en: str,
        desc_vi: str, desc_en: str, unit_price: int, category: str
    ) -> str:
        item = MenuItem(
            item_id=item_id, brand_id=brand_id, name_vi=name_vi, name_en=name_en,
            description_vi=desc_vi, description_en=desc_en, unit_price=unit_price, category=category
        )
        if item_id:
            self.da.update_menu_item(item)
            return f"Menu item #{item_id} updated successfully."
        new_id = self.da.create_menu_item(item)
        return f"Menu item #{new_id} created and enabled across active hubs."

    def archive_menu_item(self, item_id: int) -> str:
        self.da.archive_menu_item(item_id)
        return f"Menu item #{item_id} archived and hidden from customer menus."
