-- SaigonBite OFDH - Base Seed Data (Optimized)
-- Author: Nguyen Duy Khang (524H0017)
PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;

-- 1. Cloud Kitchen Hubs (3 hubs tai TP.HCM)
INSERT INTO cloud_kitchen_hub (hub_id, hub_name, district, address, lat, lng, max_active_orders, max_radius_km, status) VALUES
(1, 'SaigonBite Hub District 1', 'District 1', '120 Le Loi, District 1, HCMC', 10.7731, 106.7012, 25, 7.0, 'ACTIVE'),
(2, 'SaigonBite Hub District 3', 'District 3', '45 Vo Van Tan, District 3, HCMC', 10.7770, 106.6905, 25, 7.0, 'ACTIVE'),
(3, 'SaigonBite Hub Binh Thanh', 'Binh Thanh', '88 Dien Bien Phu, Binh Thanh, HCMC', 10.7992, 106.7115, 25, 7.0, 'ACTIVE');

-- 2. Virtual Brands (3 thuong hieu ao song ngu VI/EN)
INSERT INTO virtual_brand (brand_id, name_vi, name_en, description_vi, description_en, status) VALUES
(1, 'Phở Sài Gòn Xưa', 'Old Saigon Pho', 'Phở bò truyền thống nước dùng hầm xương 12 giờ', 'Traditional beef pho simmered for 12 hours', 'ACTIVE'),
(2, 'Bánh Mì Giòn', 'Crispy Banh Mi', 'Bánh mì nướng giòn nhân thịt nguội và pate nhà làm', 'Crispy baguette with cold cuts and homemade pate', 'ACTIVE'),
(3, 'Salad Xanh Tươi', 'Fresh Green Salad', 'Salad rau hữu cơ eat-clean chế biến mỗi ngày', 'Daily organic eat-clean salad bowls', 'ACTIVE');

-- 3. Menu Items (12 mon an song ngu day du mo ta)
INSERT INTO menu_item (item_id, brand_id, name_vi, name_en, description_vi, description_en, category, unit_price, status) VALUES
(1, 1, 'Phở Bò Tái Nạm', 'Rare & Brisket Beef Pho', 'Thịt bò tái mềm kèm nạm gầu béo ngậy', 'Tender rare beef with brisket', 'Main', 65000, 'ACTIVE'),
(2, 1, 'Phở Gà Ta', 'Free-Range Chicken Pho', 'Thịt gà ta xé phay cùng nước dùng thanh ngọt', 'Shredded free-range chicken in clear broth', 'Main', 60000, 'ACTIVE'),
(3, 1, 'Phở Đặc Biệt', 'Special Combo Pho', 'Đầy đủ tái, nạm, gầu, gân, bò viên', 'Full combo with rare beef, brisket, tendon, meatballs', 'Main', 85000, 'ACTIVE'),
(4, 1, 'Quẩy Nóng Giòn', 'Crispy Fried Dough Sticks', 'Phần 3 thanh quẩy nóng giòn ăn kèm phở', '3 crispy fried dough sticks', 'Side', 15000, 'ACTIVE'),
(5, 2, 'Bánh Mì Thịt Nguội', 'Classic Cold Cut Banh Mi', 'Chả lụa, thịt nguội, pate, đồ chua, ngò rí', 'Vietnamese ham, cold cuts, pate, pickles', 'Main', 35000, 'ACTIVE'),
(6, 2, 'Bánh Mì Gà Xé', 'Shredded Chicken Banh Mi', 'Gà xé sốt bơ trứng thơm béo', 'Shredded chicken with egg mayo', 'Main', 38000, 'ACTIVE'),
(7, 2, 'Bánh Mì Chả Cá', 'Fish Cake Banh Mi', 'Chả cá chiên nóng hổi kèm tương ớt', 'Hot fried fish cake with chili sauce', 'Main', 40000, 'ACTIVE'),
(8, 2, 'Cà Phê Sữa Đá', 'Vietnamese Iced Milk Coffee', 'Cà phê phin đậm đà pha sữa đặc', 'Strong drip coffee with condensed milk', 'Drink', 29000, 'ACTIVE'),
(9, 3, 'Salad Ức Gà Áp Chảo', 'Pan-Seared Chicken Breast Salad', 'Ức gà áp chảo, xà lách, sốt mè rang', 'Seared chicken breast with roasted sesame dressing', 'Main', 75000, 'ACTIVE'),
(10, 3, 'Salad Cá Hồi Na Uy', 'Norwegian Salmon Salad', 'Cá hồi tươi áp chảo, bơ, sốt chanh dây', 'Seared salmon, avocado, passion fruit dressing', 'Main', 110000, 'ACTIVE'),
(11, 3, 'Salad Trứng Bơ', 'Avocado & Egg Salad', 'Trứng luộc lòng đào, bơ sáp, hạt óc chó', 'Soft-boiled egg, avocado, walnuts', 'Main', 68000, 'ACTIVE'),
(12, 3, 'Nước Ép Cam Tươi', 'Fresh Orange Juice', '100% cam tươi nguyên chất không đường', '100% pure fresh-squeezed orange juice', 'Drink', 35000, 'ACTIVE');

-- 4. Hub Menu Availability (khoi tao ton kho 50 phan/mon cho ca 3 hub)
INSERT INTO hub_menu_availability (hub_id, item_id, is_available, stock_qty)
SELECT h.hub_id, m.item_id, 1, 50
FROM cloud_kitchen_hub h
CROSS JOIN menu_item m;

-- 5. Vouchers (hop le, het han, va yeu cau don toi thieu)
INSERT INTO voucher (voucher_id, code, discount_type, discount_value, min_order_amount, max_uses, used_count, valid_from, valid_to, status) VALUES
(1, 'SAIGON10', 'PERCENT', 10, 50000, 100, 2, '2026-01-01', '2026-12-31', 'ACTIVE'),
(2, 'EXPIRED20', 'PERCENT', 20, 0, 50, 10, '2025-01-01', '2025-12-31', 'EXPIRED'),
(3, 'BIGORDER50K', 'FIXED', 50000, 200000, 50, 0, '2026-01-01', '2026-12-31', 'ACTIVE');

-- 6. Customers (2 Local + 1 Foreign Tourist)
INSERT INTO customer (customer_id, customer_type, full_name, email, password_hash, language_pref, status) VALUES
(1, 'LOCAL', 'Nguyen Minh Anh', 'minhanh@example.vn', 'pbkdf2:sha256:demo_hash_1', 'VI', 'ACTIVE'),
(2, 'LOCAL', 'Tran Quoc Bao', 'quocbao@example.vn', 'pbkdf2:sha256:demo_hash_2', 'VI', 'ACTIVE'),
(3, 'TOURIST', 'John Smith', 'john.smith@tourist.com', 'pbkdf2:sha256:demo_hash_3', 'EN', 'ACTIVE');

INSERT INTO local_customer (customer_id, phone, is_verified) VALUES
(1, '0901234567', 1),
(2, '0912345678', 1);

INSERT INTO foreign_tourist (customer_id, passport_no, nationality) VALUES
(3, 'US987654321', 'USA');

-- 7. Delivery Addresses (du cac moc bien 1.0 / 2.1 / 3.2 / 7.0 / 7.5 km + khach san)
INSERT INTO delivery_address (address_id, customer_id, label, street_address, lat, lng, hotel_name, room_number, delivery_note, is_default, status) VALUES
(1, 1, 'Home (1.0 km)', '25 Nguyen Hue, District 1', 10.7731, 106.7103, NULL, NULL, 'Call at gate', 1, 'ACTIVE'),
(2, 1, 'Office (2.1 km)', '180 Cach Mang Thang 8, District 3', 10.7855, 106.6865, NULL, NULL, 'Leave at reception', 0, 'ACTIVE'),
(3, 2, 'Gym (3.2 km)', '300 Ba Thang Hai, District 10', 10.7680, 106.6722, NULL, NULL, NULL, 1, 'ACTIVE'),
(4, 2, 'Boundary (7.0 km)', '500 Nguyen Van Linh, District 7', 10.7102, 106.7012, NULL, NULL, 'Exact 7.0 km test', 0, 'ACTIVE'),
(5, 2, 'Too Far (7.5 km)', '900 Pham Van Dong, Thu Duc', 10.8406, 106.7012, NULL, NULL, 'Out of 7.0 km range', 0, 'ACTIVE'),
(6, 3, 'Hotel Rex', '141 Nguyen Hue, District 1', 10.7755, 106.7015, 'Rex Hotel Saigon', 'Room 508', 'Drop off at lobby', 1, 'ACTIVE');

-- 8. Staff Accounts & Shippers (du 4 vai tro noi bo)
INSERT INTO staff_account (staff_id, username, full_name, role, hub_id, password_hash, status) VALUES
(1, 'kitchen_q1', 'Le Van Bep 1', 'KITCHEN', 1, 'pbkdf2:sha256:staff_hash', 'ACTIVE'),
(2, 'kitchen_q3', 'Pham Thi Bep 3', 'KITCHEN', 2, 'pbkdf2:sha256:staff_hash', 'ACTIVE'),
(3, 'shipper_1', 'Nguyen Van Giao 1', 'SHIPPER', 1, 'pbkdf2:sha256:staff_hash', 'ACTIVE'),
(4, 'shipper_2', 'Tran Van Giao 2', 'SHIPPER', 2, 'pbkdf2:sha256:staff_hash', 'ACTIVE'),
(5, 'admin_1', 'System Admin', 'ADMIN', NULL, 'pbkdf2:sha256:staff_hash', 'ACTIVE'),
(6, 'manager_1', 'Operations Manager', 'MANAGER', NULL, 'pbkdf2:sha256:staff_hash', 'ACTIVE');

INSERT INTO shipper (staff_id, vehicle_plate, current_cod_holding, availability_status) VALUES
(3, '59-X1 123.45', 150000, 'AVAILABLE'),
(4, '59-X2 678.90', 0, 'AVAILABLE');

-- 9. Du lieu mau cho COD Settlement & Report Export Log (de UC10 & UC16 co lich su san)
INSERT INTO cod_settlement (shipper_id, verified_by_staff_id, shift_date, expected_cash, handed_over_cash, discrepancy_amount, status) VALUES
(3, 6, '2026-11-25', 450000, 450000, 0, 'SETTLED');

INSERT INTO report_export_log (manager_id, report_category, date_from, date_to, format) VALUES
(6, 'SALES', '2026-11-01', '2026-11-25', 'CSV');

COMMIT;