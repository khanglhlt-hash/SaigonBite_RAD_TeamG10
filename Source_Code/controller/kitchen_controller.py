# Source_Code/controller/kitchen_controller.py
# Author: Nguyen Duy Khang (524H0017)
from da.kitchen_da import KitchenDA


class KitchenController:
    def __init__(self):
        self.da = KitchenDA()

    def get_hub_queue(self, hub_id):
        return self.da.fetch_active_orders_by_hub(hub_id)

    def accept_order(self, order_id, hub_id):
        order = self.da.get_order_state(order_id, hub_id)
        if not order or order["order_state"] != "Placed":
            return False, "Chi co the nhan don o trang thai Placed (co the khach da huy)."
        self.da.update_order_state(order_id, "Confirmed")
        return True, f"Don #{order_id} da chuyen sang Confirmed."

    def start_preparation(self, order_id, hub_id):
        order = self.da.get_order_state(order_id, hub_id)
        if not order or order["order_state"] != "Confirmed":
            return False, "Chi co the bat dau nau don o trang thai Confirmed."
        self.da.update_order_state(order_id, "Preparing")
        return True, f"Don #{order_id} dang duoc che bien (Preparing)."

    def toggle_item_prepared(self, line_id, is_prepared):
        self.da.toggle_line_item_prepared(line_id, is_prepared)
        return True, "Da cap nhat trang thai mon."

    def mark_order_ready(self, order_id, hub_id):
        order = self.da.get_order_state(order_id, hub_id)
        if not order or order["order_state"] != "Preparing":
            return False, "Don phai o trang thai Preparing moi duoc bao Ready."

        unprepared = self.da.count_unprepared_items(order_id)
        if unprepared > 0:
            return False, f"Con {unprepared} mon chua duoc danh dau hoan thanh. Khong the bao Ready!"

        task_id = self.da.mark_order_ready_and_create_task(order_id)
        return True, f"Don #{order_id} da ReadyForPickup! Da tao DeliveryTask #{task_id} (shipper = NULL)."

    def report_stock_out_and_reject(self, hub_id, item_id, order_id, reason):
        if not reason or not reason.strip():
            return False, "Vui long nhap ly do tu choi don do het nguyen lieu."
        order = self.da.get_order_state(order_id, hub_id)
        if not order or order["order_state"] not in ("Placed", "Confirmed", "Preparing"):
            return False, "Trang thai don khong hop le de tu choi."

        refunded = self.da.stock_out_and_reject_order(hub_id, item_id, order_id, reason.strip())
        msg = f"Da tat mon #{item_id} tai Hub #{hub_id} va chuyen don #{order_id} sang Rejected."
        if refunded:
            msg += " Da kich hoat hoan tien online (Refunded)."
        return True, msg