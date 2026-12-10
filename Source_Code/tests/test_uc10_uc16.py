import pytest
from domain.delivery_models import DeliveryValidationService
from domain.report_models import ReportExportLog, ReportFilter


def test_cod_collection_matches_order_total():
    DeliveryValidationService.validate_cod_collection("COD", 135000, 135000)


def test_cod_collection_mismatch_rejected():
    with pytest.raises(ValueError):
        DeliveryValidationService.validate_cod_collection("COD", 135000, 100000)


def test_prepaid_order_nonzero_cod_rejected():
    with pytest.raises(ValueError):
        DeliveryValidationService.validate_cod_collection("MOMO", 135000, 135000)


def test_failure_report_requires_reason_and_photo():
    with pytest.raises(ValueError):
        DeliveryValidationService.validate_failure_report("", "proof.jpg")
    with pytest.raises(ValueError):
        DeliveryValidationService.validate_failure_report("Customer unreachable", "")


def test_cod_settlement_exact_and_discrepancy():
    exact = DeliveryValidationService.evaluate_cod_settlement(1, 1, 500000, 500000)
    assert exact.settlement_status == "Settled"
    assert exact.discrepancy_amount == 0

    short = DeliveryValidationService.evaluate_cod_settlement(1, 1, 500000, 480000)
    assert short.settlement_status == "DiscrepancyFlagged"
    assert short.discrepancy_amount == -20000


def test_report_filter_date_boundaries():
    ReportFilter("2026-01-01", "2026-12-31").validate()
    with pytest.raises(ValueError):
        ReportFilter("2026-12-01", "2026-11-01").validate()
    with pytest.raises(ValueError):
        ReportFilter("2025-01-01", "2026-01-05").validate()


def test_report_export_log_validation():
    ReportExportLog(1, "SALES", "2026-11-01", "2026-11-26", "CSV").validate()
    with pytest.raises(ValueError):
        ReportExportLog(1, "INVALID", "2026-11-01", "2026-11-26", "CSV").validate()