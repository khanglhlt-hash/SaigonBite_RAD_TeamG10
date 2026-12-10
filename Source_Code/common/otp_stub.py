# Source_Code/common/otp_stub.py
# Author: Nguyen Duy Khang (524H0017)

FIXED_OTP = "123456"
MAX_RETRIES = 3

_otp_store = {}


def send_otp(phone):
    """Gia lap gui SMS OTP va in ra console."""
    _otp_store[phone] = {"attempts": 0, "locked": False}
    print(f"[OTP STUB] Gui ma OTP cho {phone}: {FIXED_OTP}")
    return FIXED_OTP


def verify_otp(phone, input_code):
    """Kiem tra ma OTP (toi da 3 lan nhap sai)."""
    state = _otp_store.get(phone)
    if state is None:
        state = {"attempts": 0, "locked": False}
        _otp_store[phone] = state

    if state["locked"]:
        return False, "So dien thoai da bi khoa tam thoi do nhap sai OTP qua 3 lan."

    if input_code == FIXED_OTP:
        _otp_store.pop(phone, None)
        return True, "Xac thuc OTP thanh cong."

    state["attempts"] += 1
    remaining = MAX_RETRIES - state["attempts"]
    if remaining <= 0:
        state["locked"] = True
        return False, "Nhap sai OTP 3 lan. Tai khoan bi chan xac thuc."
    return False, f"Ma OTP khong dung. Con lai {remaining} lan thu."