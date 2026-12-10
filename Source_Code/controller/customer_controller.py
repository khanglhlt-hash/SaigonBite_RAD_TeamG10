# Source_Code/controller/customer_controller.py
# Author: Nguyen Duy Khang (524H0017)
from werkzeug.security import generate_password_hash
from common import otp_stub
from da.customer_da import CustomerDA
from domain.models import LocalCustomer, ForeignTourist, haversine_km


class CustomerController:
    def __init__(self):
        self.da = CustomerDA()

    def register_local_customer(self, full_name, phone, email, password):
        if not full_name or not LocalCustomer.is_valid_vn_phone(phone):
            return False, "Ho ten khong hop le hoac SDT VN phai gom 10 chu so bat dau bang 0.", None
        if not password or len(password) < 6:
            return False, "Mat khau phai co it nhat 6 ky tu.", None

        is_dup, msg = self.da.check_duplicate_credentials(phone=phone, email=email)
        if is_dup:
            return False, msg, None

        pwd_hash = generate_password_hash(password, method="pbkdf2:sha256")
        cid = self.da.insert_local_customer(full_name, email, phone, pwd_hash)
        otp_stub.send_otp(phone)
        return True, "Da gui ma OTP (123456). Vui long xac thuc de kich hoat.", cid

    def verify_local_otp(self, phone, otp_code):
        ok, msg = otp_stub.verify_otp(phone, otp_code)
        if not ok:
            return False, msg, None
        user = self.da.mark_local_verified(phone)
        return True, msg, user

    def register_foreign_tourist(self, full_name, passport_no, nationality, email, password):
        if not full_name or not email or not ForeignTourist.is_valid_passport(passport_no):
            return False, "Vui long nhap day du ho ten, email va so ho chieu hop le (6-15 ky tu).", None
        if not password or len(password) < 6:
            return False, "Password must be at least 6 characters.", None

        is_dup, msg = self.da.check_duplicate_credentials(email=email, passport_no=passport_no)
        if is_dup:
            return False, msg, None

        pwd_hash = generate_password_hash(password, method="pbkdf2:sha256")
        cid = self.da.insert_foreign_tourist(full_name, email, passport_no, nationality, pwd_hash)
        return True, "Tourist account created (English UI, COD limit 500,000 VND).", cid

    def get_address_dashboard(self, customer_id):
        return self.da.find_customer_with_addresses(customer_id)

    def _nearest_hub_distance(self, lat, lng):
        hubs = self.da.find_active_hubs()
        if not hubs:
            return 999.0, 7.0
        distances = [(haversine_km(lat, lng, h["lat"], h["lng"]), h["max_radius_km"]) for h in hubs]
        return min(distances, key=lambda x: x[0])

    def create_delivery_address(self, customer_id, label, street, lat, lng,
                                hotel_name="", room_number="", delivery_note="", is_default=0):
        try:
            lat_f, lng_f = float(lat), float(lng)
        except (TypeError, ValueError):
            return False, "Toa do Lat/Lng khong hop le. Vui long nhap so thuc."
        nearest_km, max_radius = self._nearest_hub_distance(lat_f, lng_f)
        self.da.insert_address(
            customer_id, label, street, lat_f, lng_f,
            hotel_name or None, room_number or None, delivery_note or None, int(bool(is_default))
        )
        if nearest_km > max_radius:
            return True, f"Da luu dia chi nhung CANH BAO: cach hub gan nhat {nearest_km} km (> {max_radius} km, ngoai vung giao)."
        return True, f"Them dia chi thanh cong (cach hub gan nhat {nearest_km} km)."

    def update_delivery_address(self, address_id, customer_id, label, street, lat, lng,
                                hotel_name="", room_number="", delivery_note="", is_default=0):
        try:
            lat_f, lng_f = float(lat), float(lng)
        except (TypeError, ValueError):
            return False, "Toa do Lat/Lng khong hop le. Vui long nhap so thuc."
        nearest_km, max_radius = self._nearest_hub_distance(lat_f, lng_f)
        self.da.update_address(
            address_id, customer_id, label, street, lat_f, lng_f,
            hotel_name or None, room_number or None, delivery_note or None, int(bool(is_default))
        )
        if nearest_km > max_radius:
            return True, f"Da cap nhat dia chi (CANH BAO: {nearest_km} km > {max_radius} km)."
        return True, f"Cap nhat dia chi thanh cong ({nearest_km} km)."

    def delete_or_archive_address(self, address_id, customer_id):
        mode = self.da.delete_or_archive_address(address_id, customer_id)
        if mode == "ARCHIVED":
            return True, "Dia chi da gan voi don hang cu nen duoc luu tru mem (Soft-Archived)."
        return True, "Da xoa vinh vien dia chi chua su dung (Hard Deleted)."