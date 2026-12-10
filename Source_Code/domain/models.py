# Source_Code/domain/models.py
# Author: Nguyen Duy Khang (524H0017)
import math
import re


class Customer:
    def __init__(self, customer_id, customer_type, full_name, email,
                 password_hash=None, language_pref="VI", status="ACTIVE"):
        self.customer_id = customer_id
        self.customer_type = customer_type
        self.full_name = full_name
        self.email = email
        self.password_hash = password_hash
        self.language_pref = language_pref
        self.status = status

    def is_eligible_for_cod(self, total_amount):
        return True


class LocalCustomer(Customer):
    """Da bo loyalty_points theo quyet dinh D6."""
    def __init__(self, customer_id, full_name, email, phone,
                 password_hash=None, is_verified=0, status="ACTIVE"):
        super().__init__(customer_id, "LOCAL", full_name, email,
                         password_hash, "VI", status)
        self.phone = phone
        self.is_verified = is_verified

    @staticmethod
    def is_valid_vn_phone(phone):
        return bool(re.fullmatch(r"0\d{9}", phone or ""))


class ForeignTourist(Customer):
    """Da bo hotel_name/room_number khoi ForeignTourist theo D7."""
    MAX_COD_LIMIT = 500000

    def __init__(self, customer_id, full_name, email, passport_no,
                 nationality="", password_hash=None, status="ACTIVE"):
        super().__init__(customer_id, "TOURIST", full_name, email,
                         password_hash, "EN", status)
        self.passport_no = passport_no
        self.nationality = nationality

    @staticmethod
    def is_valid_passport(passport_no):
        return bool(re.fullmatch(r"[A-Za-z0-9]{6,15}", passport_no or ""))

    def is_eligible_for_cod(self, total_amount):
        return total_amount <= self.MAX_COD_LIMIT


class DeliveryAddress:
    """Luu thong tin khach san (hotel_name, room_number, delivery_note) theo D7."""
    def __init__(self, address_id, customer_id, label, street_address, lat, lng,
                 hotel_name=None, room_number=None, delivery_note=None,
                 is_default=0, status="ACTIVE"):
        self.address_id = address_id
        self.customer_id = customer_id
        self.label = label
        self.street_address = street_address
        self.lat = float(lat)
        self.lng = float(lng)
        self.hotel_name = hotel_name
        self.room_number = room_number
        self.delivery_note = delivery_note
        self.is_default = is_default
        self.status = status


def haversine_km(lat1, lng1, lat2, lng2):
    """Tinh khoang cach theo km giua 2 toa do GPS."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)