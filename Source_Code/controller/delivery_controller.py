# Source_Code/controller/delivery_controller.py
# Author: Vo Khoi Nguyen (524H0114) - Integrated by Team G10
from typing import Any, Dict
from da.delivery_da import DeliveryDA
from domain.delivery_models import CODSettlementResult


class DeliveryController:
    def __init__(self):
        self.da = DeliveryDA()

    def get_dashboard_data(self, shipper_id: int) -> Dict[str, Any]:
        return {
            "shipper": self.da.get_shipper_summary(shipper_id),
            "ready_tasks": self.da.list_ready_unassigned_tasks(),
            "active_tasks": self.da.list_shipper_active_tasks(shipper_id),
            "settlements": self.da.list_recent_settlements(shipper_id),
        }

    def pickup_task(self, task_id: int, shipper_id: int) -> int:
        return self.da.claim_and_pickup_atomic(task_id, shipper_id)

    def complete_task(self, task_id: int, shipper_id: int, cod_collected: int) -> int:
        return self.da.complete_delivery_atomic(task_id, shipper_id, cod_collected)

    def fail_task(self, task_id: int, shipper_id: int, reason: str, proof_photo: str) -> int:
        return self.da.fail_delivery_atomic(task_id, shipper_id, reason, proof_photo)

    def settle_cod(self, shipper_id: int, hub_id: int, handed_over_amount: int) -> CODSettlementResult:
        return self.da.settle_cod_shift_atomic(shipper_id, hub_id, handed_over_amount)
