import pytest
from domain.order_models import OrderLineItem, PricingService, Voucher


@pytest.mark.parametrize(
    "distance_km,expected_fee",
    [
        (0.5, 15000),
        (2.0, 15000),
        (2.1, 17500),
        (2.5, 17500),
        (3.2, 22500),
        (7.0, 40000),
    ],
)
def test_delivery_fee_boundaries(distance_km, expected_fee):
    assert PricingService.calculate_delivery_fee(distance_km) == expected_fee


def test_delivery_fee_exceeds_max_radius():
    with pytest.raises(ValueError):
        PricingService.calculate_delivery_fee(7.01)


def test_quiet_hub_and_voucher_discount_cap():
    items = [OrderLineItem(menu_item_id=1, item_name="Rare Beef Pho", unit_price=80000, quantity=1)]
    voucher = Voucher(
        voucher_id=1,
        code="BIG100K",
        discount_type="FIXED",
        discount_value=100000,
        min_order_amount=50000,
        max_uses=10,
        used_count=0,
        is_active=True,
    )
    summary = PricingService.calculate_order_totals(
        items=items,
        distance_km=2.0,
        is_quiet_hub=True,
        voucher=voucher,
        customer_type="LOCAL",
        payment_method="MOMO",
    )
    assert summary.subtotal == 80000
    assert summary.total_discount == 80000
    assert summary.delivery_fee == 15000
    assert summary.grand_total == 15000


def test_tourist_cod_above_limit_rejected():
    items = [OrderLineItem(menu_item_id=1, item_name="Combo Feast", unit_price=550000, quantity=1)]
    with pytest.raises(ValueError):
        PricingService.calculate_order_totals(
            items=items,
            distance_km=2.0,
            is_quiet_hub=False,
            voucher=None,
            customer_type="TOURIST",
            payment_method="COD",
        )


def test_tourist_card_above_cod_limit_allowed():
    items = [OrderLineItem(menu_item_id=1, item_name="Combo Feast", unit_price=550000, quantity=1)]
    summary = PricingService.calculate_order_totals(
        items=items,
        distance_km=2.0,
        is_quiet_hub=False,
        voucher=None,
        customer_type="TOURIST",
        payment_method="STRIPE_CARD",
    )
    assert summary.grand_total == 565000