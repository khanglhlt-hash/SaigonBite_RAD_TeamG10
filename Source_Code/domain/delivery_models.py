from dataclasses import dataclass
from typing import Optional


VALID_FAILURE_REASONS = {
    "CUSTOMER_UNREACHABLE",
    "WRONG_ADDRESS",
    "CUSTOMER_REFUSED",
    "FOOD_DAMAGED",
    "WEATHER_OR_TRAFFIC",
}


@dataclass
class DeliveryTask:
    task_id: int
    order_id: int
    shipper_id: Optional[int]
    task_status: str
    cod_collected: int = 0
    failure_reason: Optional[str] = None
    failure_photo_path: Optional[str] = None


@dataclass
class CODSettlementResult:
    shipper_id: int
    hub_id: int
    expected_cod_amount: int
    handed_over_amount: int
    discrepancy_amount: int
    settlement_status: str


class DeliveryValidationService:
    @staticmethod
    def validate_cod_collection(payment_method: str, expected_total: int, cod_collected: int) -> None:
        if cod_collected < 0:
            raise ValueError("Collected COD amount cannot be negative.")
        if payment_method.upper() == "COD" and cod_collected != expected_total:
            raise ValueError("Collected COD cash must match the order grand total.")
        if payment_method.upper() != "COD" and cod_collected != 0:
            raise ValueError("Prepaid orders must record zero COD collection.")

    @staticmethod
    def validate_failure_report(reason: str, photo_path: str) -> None:
        if not reason or not reason.strip():
            raise ValueError("A mandatory failure reason is required.")
        if not photo_path or not photo_path.strip():
            raise ValueError("Photo proof is required when reporting a delivery failure.")

    @staticmethod
    def evaluate_cod_settlement(
        shipper_id: int,
        hub_id: int,
        expected_cod: int,
        handed_over: int,
    ) -> CODSettlementResult:
        if handed_over < 0:
            raise ValueError("Handed-over cash amount cannot be negative.")
        discrepancy = handed_over - expected_cod
        status = "Settled" if discrepancy == 0 else "DiscrepancyFlagged"
        return CODSettlementResult(
            shipper_id=shipper_id,
            hub_id=hub_id,
            expected_cod_amount=expected_cod,
            handed_over_amount=handed_over,
            discrepancy_amount=discrepancy,
            settlement_status=status,
        )