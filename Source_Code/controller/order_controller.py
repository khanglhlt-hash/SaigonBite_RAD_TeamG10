# Source_Code/controller/order_controller.py
# Author: Nguyen Phan Anh Tuan (524H0135) - Integrated by Team G10
from typing import Any, Dict, List, Optional, Tuple
from da.order_da import BusyKitchenError, OrderDA
from domain.order_models import Order, OrderLineItem, PricingService


class OrderController:
    def __init__(self):
        self.da = OrderDA()

    def get_checkout_context(self, customer_id: int, customer_type: str, selected_hub_id: Optional[int] = None) -> Dict[str, Any]:
        hubs = self.da.list_hubs_with_load()
        if selected_hub_id is None and hubs:
            selected_hub_id = hubs[0]["hub_id"]
        selected_hub = next((h for h in hubs if h["hub_id"] == selected_hub_id), None)
        hub_lat = selected_hub["lat"] if selected_hub else None
        hub_lng = selected_hub["lng"] if selected_hub else None
        addresses = self.da.get_customer_addresses(customer_id, hub_lat, hub_lng)
        menu_items = self.da.list_available_menu_items(selected_hub_id) if selected_hub_id else []
        quiet_alternatives = (
            self.da.find_quiet_alternative_hubs(selected_hub_id)
            if (selected_hub and selected_hub["is_busy"])
            else []
        )
        return {
            "customer_type": customer_type,
            "hubs": hubs,
            "selected_hub": selected_hub,
            "quiet_alternatives": quiet_alternatives,
            "addresses": addresses,
            "menu_items": menu_items,
        }

    def place_order(
        self,
        customer_id: int,
        customer_type: str,
        hub_id: int,
        address_id: int,
        distance_km: float,
        item_quantities: Dict[int, int],
        voucher_code: str,
        payment_method: str,
    ) -> Tuple[int, int]:
        available = self.da.list_available_menu_items(hub_id)
        item_lookup = {item["item_id"]: item for item in available}
        order_items: List[OrderLineItem] = []
        for item_id, qty in item_quantities.items():
            if qty > 0 and item_id in item_lookup:
                data = item_lookup[item_id]
                order_items.append(OrderLineItem(item_id, data["name_en"], int(data["unit_price"]), qty))

        hub_summary = self.da.get_hub_load_summary(hub_id)
        if not hub_summary:
            raise ValueError("Selected hub is unavailable.")
        if hub_summary["active_orders"] >= hub_summary["max_active_orders"]:
            raise BusyKitchenError(
                "Selected hub is currently full (25/25 active orders).",
                self.da.find_quiet_alternative_hubs(hub_id),
            )

        is_quiet_hub = hub_summary["active_orders"] < (hub_summary["max_active_orders"] * 0.5)
        voucher = self.da.get_active_voucher(voucher_code) if voucher_code.strip() else None
        totals = PricingService.calculate_order_totals(
            order_items, distance_km, is_quiet_hub, voucher, customer_type, payment_method
        )
        new_order = Order(
            customer_id=customer_id, hub_id=hub_id, address_id=address_id, distance_km=distance_km,
            payment_method=payment_method, items=order_items,
            voucher_id=voucher.voucher_id if voucher else None,
            is_quiet_hub_applied=is_quiet_hub, subtotal=totals.subtotal,
            delivery_fee=totals.delivery_fee, voucher_discount=totals.voucher_discount,
            quiet_discount=totals.quiet_hub_discount, discount_amount=totals.total_discount,
            grand_total=totals.grand_total, status="Placed",
        )
        order_id = self.da.create_order_atomic(new_order)
        return order_id, totals.grand_total
