from dataclasses import dataclass
from datetime import date
from typing import Optional


MAX_REPORT_WINDOW_DAYS = 365
VALID_REPORT_TYPES = {"SALES", "WORKLOAD", "DELIVERY"}
VALID_EXPORT_FORMATS = {"CSV", "PDF"}


@dataclass
class ReportFilter:
    start_date: str
    end_date: str
    hub_id: Optional[int] = None

    def validate(self) -> None:
        try:
            start = date.fromisoformat(self.start_date)
            end = date.fromisoformat(self.end_date)
        except ValueError as exc:
            raise ValueError("Dates must follow the YYYY-MM-DD format.") from exc
        if start > end:
            raise ValueError("Start date cannot be later than end date.")
        if (end - start).days > MAX_REPORT_WINDOW_DAYS:
            raise ValueError("Report date range cannot exceed 365 days.")


@dataclass
class ReportExportLog:
    manager_id: int
    report_type: str
    start_date: str
    end_date: str
    export_format: str = "CSV"

    def validate(self) -> None:
        if self.report_type.upper() not in VALID_REPORT_TYPES:
            raise ValueError("Unsupported report type.")
        if self.export_format.upper() not in VALID_EXPORT_FORMATS:
            raise ValueError("Unsupported export format.")