-- SaigonBite OFDH - Busy Hub Demo Data (Fill Hub 1 to exact 25/25 active orders)
-- Author: Nguyen Duy Khang (524H0017)
PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;

-- Chen bo sung don Preparing vao Hub 1 de tong active orders dat chinh xac 25/25
WITH RECURSIVE
existing(n) AS (
    SELECT COUNT(*) FROM orders
    WHERE hub_id = 1 AND order_state IN ('Placed', 'Confirmed', 'Preparing')
),
cnt(x) AS (
    SELECT 1
    WHERE (SELECT n FROM existing) < 25
    UNION ALL
    SELECT x + 1 FROM cnt
    WHERE x < (25 - (SELECT n FROM existing))
)
INSERT INTO orders (customer_id, hub_id, address_id, distance_km, subtotal, delivery_fee, total_amount, order_state)
SELECT 1, 1, 1, 1.0, 65000, 15000, 80000, 'Preparing'
FROM cnt;

-- Tu dong gan chi tiet mon an & giao dich COD cho cac don Preparing vua tao (tranh don rong tren KDS)
INSERT INTO order_line_item (order_id, item_id, quantity, unit_price_at_order, is_prepared)
SELECT o.order_id, 1, 1, 65000, 0
FROM orders o
LEFT JOIN order_line_item li ON o.order_id = li.order_id
WHERE o.hub_id = 1 AND o.order_state = 'Preparing' AND li.line_id IS NULL;

INSERT INTO payment_transaction (order_id, method, amount, payment_status)
SELECT o.order_id, 'COD', o.total_amount, 'PendingCOD'
FROM orders o
LEFT JOIN payment_transaction p ON o.order_id = p.order_id
WHERE o.hub_id = 1 AND o.order_state = 'Preparing' AND p.payment_id IS NULL;

COMMIT;