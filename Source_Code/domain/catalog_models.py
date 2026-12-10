from dataclasses import dataclass
from typing import Optional


@dataclass
class VirtualBrand:
    name_vi: str
    name_en: str
    description_vi: str = ""
    description_en: str = ""
    brand_id: Optional[int] = None
    is_archived: bool = False

    def validate(self) -> None:
        if not self.name_vi or not self.name_vi.strip():
            raise ValueError("Vietnamese brand name is required.")
        if not self.name_en or not self.name_en.strip():
            raise ValueError("English brand name is required.")


@dataclass
class MenuItem:
    brand_id: int
    name_vi: str
    name_en: str
    unit_price: int
    category: str
    description_vi: str = ""
    description_en: str = ""
    item_id: Optional[int] = None
    is_archived: bool = False

    def validate(self) -> None:
        if self.brand_id <= 0:
            raise ValueError("A valid virtual brand is required.")
        if not self.name_vi or not self.name_vi.strip():
            raise ValueError("Vietnamese menu item name is required.")
        if not self.name_en or not self.name_en.strip():
            raise ValueError("English menu item name is required.")
        if self.unit_price <= 0:
            raise ValueError("Unit price must be greater than zero.")
        if not self.category or not self.category.strip():
            raise ValueError("Category tag is required.")


@dataclass
class HubMenuAvailability:
    hub_id: int
    item_id: int
    is_available: bool = True