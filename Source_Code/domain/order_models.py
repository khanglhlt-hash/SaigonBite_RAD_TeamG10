# Source_Code/domain/order_models.py
from dataclasses import dataclass, field
from typing import List, Optional
import math

MAX_DELIVERY_RADIUS_KM = 7.0
BASE_DISTANCE_KM = 2.0
BASE_DELIVERY_FEE_VND = 15000
STEP_DISTANCE_KM = 0.5
STEP_FEE_VND = 2500
QUIET_HUB_DISCOUNT_RATE = 0.05
TOURIST_COD_LIMIT_VND = 500000
LOCAL_PAYMENT_METHODS = {"COD", "MOMO", "ZALOPAY", "VIETQR"}
TOURIST_PAYMENT_METHODS = {"COD", "INTL_CARD", "STRIPE_CARD", "VNPAY_INTL"}


@dataclass
class OrderLineItem:
    menu_item_id: int
    item_name: str
    unit_price: int
    quantity: int

    @property
    def line_total(self) -> int:
        if self.quantity <= 0 or self.unit_price <= 0:
            raise ValueError("Item quantity and unit price must be positive.")
        return self.unit_price * self.quantity


@dataclass
class Voucher:
    voucher_id: int
    code: str
    discount_type: str
    discount_value: int
    min_order_amount: int
    max_uses: int
    used_count: int
    is_active: bool

    def calculate_discount(self, subtotal: int) -> int:
        if not self.is_active:
            raise ValueError("Voucher is inactive or expired.")
        if self.used_count >= self.max_uses:
            raise ValueError("Voucher usage limit has been reached.")
        if subtotal < self.min_order_amount:
            raise ValueError("Order subtotal does not meet the voucher minimum.")
        if self.discount_type == "PERCENT":
            return int(round(subtotal * (self.discount_value / 100.0)))
        return int(self.discount_value)


@dataclass
class OrderPricingSummary:
    subtotal: int
    delivery_fee: int
    quiet_hub_discount: int
    voucher_discount: int
    total_discount: int
    grand_total: int


@dataclass
class Order:
    customer_id: int
    hub_id: int
    address_id: int
    distance_km: float
    payment_method: str
    items: List[OrderLineItem] = field(default_factory=list)
    voucher_id: Optional[int] = None
    is_quiet_hub_applied: bool = False
    subtotal: int = 0
    delivery_fee: int = 0
    voucher_discount: int = 0
    quiet_discount: int = 0
    discount_amount: int = 0
    grand_total: int = 0
    status: str = "Placed"


class PricingService:
    @staticmethod
    def calculate_delivery_fee(distance_km: float) -> int:
        if distance_km < 0:
            raise ValueError("Delivery distance cannot be negative.")
        if distance_km > MAX_DELIVERY_RADIUS_KM:
            raise ValueError("Delivery address exceeds the 7.0 km maximum radius.")
        if distance_km <= BASE_DISTANCE_KM:
            return BASE_DELIVERY_FEE_VND
        excess_km = round(distance_km - BASE_DISTANCE_KM, 6)
        steps = math.ceil(excess_km / STEP_DISTANCE_KM)
        return BASE_DELIVERY_FEE_VND + (steps * STEP_FEE_VND)

    @staticmethod
    def validate_payment_method(customer_type: str, payment_method: str, grand_total: int) -> None:
        normalized_type = customer_type.upper()
        normalized_method = payment_method.upper()
        if normalized_type == "LOCAL":
            if normalized_method not in LOCAL_PAYMENT_METHODS:
                raise ValueError("Unsupported payment method for local customer.")
        elif normalized_type == "TOURIST":
            if normalized_method not in TOURIST_PAYMENT_METHODS:
                raise ValueError("Unsupported payment method for foreign tourist.")
            if normalized_method == "COD" and grand_total > TOURIST_COD_LIMIT_VND:
                raise ValueError("Foreign tourist COD limit is 500,000 VND per order.")
        else:
            raise ValueError("Unknown customer type.")

    @classmethod
    def calculate_order_totals(cls, items: List[OrderLineItem], distance_km: float, is_quiet_hub: bool,
                               voucher: Optional[Voucher], customer_type: str, payment_method: str) -> OrderPricingSummary:
        if not items:
            raise ValueError("Order must contain at least one menu item.")
        subtotal = sum(item.line_total for item in items)
        delivery_fee = cls.calculate_delivery_fee(distance_km)
        quiet_hub_discount = int(round(subtotal * QUIET_HUB_DISCOUNT_RATE)) if is_quiet_hub else 0
        voucher_discount = voucher.calculate_discount(subtotal) if voucher is not None else 0
        total_discount = min(quiet_hub_discount + voucher_discount, subtotal)
        grand_total = (subtotal - total_discount) + delivery_fee
        cls.validate_payment_method(customer_type, payment_method, grand_total)
        return OrderPricingSummary(
            subtotal=subtotal, delivery_fee=delivery_fee, quiet_hub_discount=quiet_hub_discount,
            voucher_discount=voucher_discount, total_discount=total_discount, grand_total=grand_total
        )
