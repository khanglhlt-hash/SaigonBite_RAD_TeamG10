-- SaigonBite OFDH - Relational Database Schema (SQLite)
-- Author: Nguyen Duy Khang (524H0017)
PRAGMA foreign_keys = ON;

CREATE TABLE customer (
    customer_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_type TEXT NOT NULL CHECK (customer_type IN ('LOCAL', 'TOURIST')),
    full_name     TEXT NOT NULL,
    email         TEXT UNIQUE,
    password_hash TEXT,
    language_pref TEXT NOT NULL DEFAULT 'VI' CHECK (language_pref IN ('VI', 'EN')),
    status        TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'ARCHIVED')),
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE local_customer (
    customer_id INTEGER PRIMARY KEY,
    phone       TEXT NOT NULL UNIQUE,
    is_verified INTEGER NOT NULL DEFAULT 0 CHECK (is_verified IN (0, 1)),
    FOREIGN KEY (customer_id) REFERENCES customer(customer_id) ON DELETE CASCADE
);

CREATE TABLE foreign_tourist (
    customer_id INTEGER PRIMARY KEY,
    passport_no TEXT NOT NULL UNIQUE,
    nationality TEXT,
    FOREIGN KEY (customer_id) REFERENCES customer(customer_id) ON DELETE CASCADE
);

CREATE TABLE delivery_address (
    address_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id    INTEGER NOT NULL,
    label          TEXT NOT NULL,
    street_address TEXT NOT NULL,
    lat            REAL NOT NULL,
    lng            REAL NOT NULL,
    hotel_name     TEXT,
    room_number    TEXT,
    delivery_note  TEXT,
    is_default     INTEGER NOT NULL DEFAULT 0 CHECK (is_default IN (0, 1)),
    status         TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'ARCHIVED')),
    FOREIGN KEY (customer_id) REFERENCES customer(customer_id) ON DELETE CASCADE
);

CREATE TABLE cloud_kitchen_hub (
    hub_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    hub_name          TEXT NOT NULL UNIQUE,
    district          TEXT NOT NULL,
    address           TEXT NOT NULL,
    lat               REAL NOT NULL,
    lng               REAL NOT NULL,
    max_active_orders INTEGER NOT NULL DEFAULT 25 CHECK (max_active_orders > 0),
    max_radius_km     REAL NOT NULL DEFAULT 7.0 CHECK (max_radius_km > 0),
    status            TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'INACTIVE'))
);

CREATE TABLE virtual_brand (
    brand_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name_vi        TEXT NOT NULL UNIQUE,
    name_en        TEXT NOT NULL UNIQUE,
    description_vi TEXT,
    description_en TEXT,
    status         TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'ARCHIVED'))
);

CREATE TABLE menu_item (
    item_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    brand_id       INTEGER NOT NULL,
    name_vi        TEXT NOT NULL,
    name_en        TEXT NOT NULL,
    description_vi TEXT,
    description_en TEXT,
    category       TEXT NOT NULL,
    unit_price     INTEGER NOT NULL CHECK (unit_price > 0),
    status         TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'ARCHIVED')),
    FOREIGN KEY (brand_id) REFERENCES virtual_brand(brand_id),
    UNIQUE (brand_id, name_vi),
    UNIQUE (brand_id, name_en)
);

CREATE TABLE hub_menu_availability (
    hub_id       INTEGER NOT NULL,
    item_id      INTEGER NOT NULL,
    is_available INTEGER NOT NULL DEFAULT 1 CHECK (is_available IN (0, 1)),
    stock_qty    INTEGER NOT NULL DEFAULT 50 CHECK (stock_qty >= 0),
    updated_at   TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (hub_id, item_id),
    FOREIGN KEY (hub_id) REFERENCES cloud_kitchen_hub(hub_id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES menu_item(item_id) ON DELETE CASCADE
);

CREATE TABLE voucher (
    voucher_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    code             TEXT NOT NULL UNIQUE,
    discount_type    TEXT NOT NULL CHECK (discount_type IN ('PERCENT', 'FIXED')),
    discount_value   INTEGER NOT NULL CHECK (discount_value > 0),
    min_order_amount INTEGER NOT NULL DEFAULT 0 CHECK (min_order_amount >= 0),
    max_uses         INTEGER NOT NULL DEFAULT 100 CHECK (max_uses > 0),
    used_count       INTEGER NOT NULL DEFAULT 0 CHECK (used_count >= 0),
    valid_from       TEXT NOT NULL,
    valid_to         TEXT NOT NULL,
    status           TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'EXPIRED', 'INACTIVE'))
);

CREATE TABLE staff_account (
    staff_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    full_name     TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('KITCHEN', 'SHIPPER', 'ADMIN', 'MANAGER')),
    hub_id        INTEGER,
    password_hash TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'INACTIVE')),
    FOREIGN KEY (hub_id) REFERENCES cloud_kitchen_hub(hub_id)
);

CREATE TABLE shipper (
    staff_id            INTEGER PRIMARY KEY,
    vehicle_plate       TEXT NOT NULL,
    current_cod_holding INTEGER NOT NULL DEFAULT 0 CHECK (current_cod_holding >= 0),
    availability_status TEXT NOT NULL DEFAULT 'AVAILABLE' CHECK (availability_status IN ('AVAILABLE', 'BUSY', 'OFFLINE')),
    FOREIGN KEY (staff_id) REFERENCES staff_account(staff_id) ON DELETE CASCADE
);

CREATE TABLE orders (
    order_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id       INTEGER NOT NULL,
    hub_id            INTEGER NOT NULL,
    address_id        INTEGER NOT NULL,
    voucher_id        INTEGER,
    distance_km       REAL NOT NULL CHECK (distance_km >= 0 AND distance_km <= 7.0),
    subtotal          INTEGER NOT NULL CHECK (subtotal >= 0),
    delivery_fee      INTEGER NOT NULL CHECK (delivery_fee >= 0),
    voucher_discount  INTEGER NOT NULL DEFAULT 0 CHECK (voucher_discount >= 0),
    quiet_discount    INTEGER NOT NULL DEFAULT 0 CHECK (quiet_discount >= 0),
    total_amount      INTEGER NOT NULL CHECK (total_amount >= 0),
    order_state       TEXT NOT NULL DEFAULT 'Placed' CHECK (order_state IN (
        'Placed', 'Confirmed', 'Preparing', 'ReadyForPickup',
        'OutForDelivery', 'Delivered', 'Rejected', 'Cancelled',
        'DeliveryFailed', 'Refunded'
    )),
    rejection_reason  TEXT,
    created_at        TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at        TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (customer_id) REFERENCES customer(customer_id),
    FOREIGN KEY (hub_id) REFERENCES cloud_kitchen_hub(hub_id),
    FOREIGN KEY (address_id) REFERENCES delivery_address(address_id),
    FOREIGN KEY (voucher_id) REFERENCES voucher(voucher_id)
);

CREATE TABLE order_line_item (
    line_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id            INTEGER NOT NULL,
    item_id             INTEGER NOT NULL,
    quantity            INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_at_order INTEGER NOT NULL CHECK (unit_price_at_order > 0),
    is_prepared         INTEGER NOT NULL DEFAULT 0 CHECK (is_prepared IN (0, 1)),
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES menu_item(item_id)
);

CREATE TABLE payment_transaction (
    payment_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id        INTEGER NOT NULL UNIQUE,
    method          TEXT NOT NULL CHECK (method IN ('COD', 'MOMO', 'ZALOPAY', 'VIETQR', 'INTL_CARD')),
    amount          INTEGER NOT NULL CHECK (amount >= 0),
    payment_status  TEXT NOT NULL CHECK (payment_status IN ('PendingCOD', 'Authorized', 'Paid', 'Declined', 'Refunded', 'Voided')),
    transaction_ref TEXT,
    paid_at         TEXT,
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE
);

CREATE TABLE delivery_task (
    task_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id       INTEGER NOT NULL UNIQUE,
    shipper_id     INTEGER,
    task_status    TEXT NOT NULL DEFAULT 'PendingPickup' CHECK (task_status IN ('PendingPickup', 'OutForDelivery', 'Delivered', 'DeliveryFailed')),
    picked_up_at   TEXT,
    completed_at   TEXT,
    cod_collected  INTEGER NOT NULL DEFAULT 0 CHECK (cod_collected >= 0),
    failure_reason TEXT,
    proof_photo    TEXT,
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
    FOREIGN KEY (shipper_id) REFERENCES shipper(staff_id)
);

CREATE TABLE cod_settlement (
    settlement_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    shipper_id           INTEGER NOT NULL,
    verified_by_staff_id INTEGER,
    shift_date           TEXT NOT NULL,
    expected_cash        INTEGER NOT NULL CHECK (expected_cash >= 0),
    handed_over_cash     INTEGER NOT NULL CHECK (handed_over_cash >= 0),
    discrepancy_amount   INTEGER NOT NULL DEFAULT 0,
    status               TEXT NOT NULL CHECK (status IN ('SETTLED', 'DISCREPANCY_FLAGGED')),
    settled_at           TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (shipper_id) REFERENCES shipper(staff_id),
    FOREIGN KEY (verified_by_staff_id) REFERENCES staff_account(staff_id)
);

CREATE TABLE order_review (
    review_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id    INTEGER NOT NULL UNIQUE,
    customer_id INTEGER NOT NULL,
    rating      INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment     TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (customer_id) REFERENCES customer(customer_id)
);

CREATE TABLE complaint_refund (
    complaint_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id      INTEGER NOT NULL,
    manager_id    INTEGER,
    reason        TEXT NOT NULL,
    refund_amount INTEGER NOT NULL DEFAULT 0 CHECK (refund_amount >= 0),
    status        TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN', 'APPROVED', 'REJECTED', 'CLOSED')),
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (manager_id) REFERENCES staff_account(staff_id)
);

CREATE TABLE report_export_log (
    log_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    manager_id      INTEGER NOT NULL,
    report_category TEXT NOT NULL CHECK (report_category IN ('SALES', 'HUB_WORKLOAD', 'DELIVERY_COD')),
    date_from       TEXT NOT NULL,
    date_to         TEXT NOT NULL,
    format          TEXT NOT NULL CHECK (format IN ('CSV', 'PDF')),
    exported_at     TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (manager_id) REFERENCES staff_account(staff_id)
);

CREATE INDEX idx_orders_hub_state ON orders(hub_id, order_state);
CREATE INDEX idx_orders_created_at ON orders(created_at);
CREATE INDEX idx_delivery_task_status ON delivery_task(task_status, shipper_id);
CREATE INDEX idx_address_customer ON delivery_address(customer_id, status);
