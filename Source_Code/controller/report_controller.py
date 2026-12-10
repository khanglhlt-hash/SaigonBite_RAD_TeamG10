# Source_Code/controller/report_controller.py
# Author: Vo Khoi Nguyen (524H0114) - Integrated by Team G10
import csv
import io
from typing import Any, Dict, Optional, Tuple
from da.report_da import ReportDA
from domain.report_models import ReportExportLog, ReportFilter


class ReportController:
    def __init__(self):
        self.da = ReportDA()

    def get_dashboard_data(self, start_date: str, end_date: str, hub_id: Optional[int] = None) -> Dict[str, Any]:
        rf = ReportFilter(start_date=start_date, end_date=end_date, hub_id=hub_id)
        rf.validate()
        return {
            "hubs": self.da.list_hubs(),
            "start_date": start_date,
            "end_date": end_date,
            "selected_hub_id": hub_id,
            "sales_rows": self.da.get_sales_by_brand_and_hub(rf),
            "workload_rows": self.da.get_hub_workload_utilization(rf),
            "delivery_rows": self.da.get_shipper_delivery_performance(rf),
            "export_logs": self.da.list_recent_export_logs(),
        }

    def list_metadata(self) -> Dict[str, Any]:
        return {"hubs": self.da.list_hubs(), "export_logs": self.da.list_recent_export_logs()}

    def export_csv(self, manager_id: int, report_type: str, start_date: str, end_date: str, hub_id: Optional[int] = None) -> Tuple[str, str]:
        rtype = report_type.upper()
        rf = ReportFilter(start_date=start_date, end_date=end_date, hub_id=hub_id)
        rf.validate()
        if rtype == "SALES":
            rows = self.da.get_sales_by_brand_and_hub(rf)
        elif rtype == "WORKLOAD":
            rows = self.da.get_hub_workload_utilization(rf)
        elif rtype == "DELIVERY":
            rows = self.da.get_shipper_delivery_performance(rf)
        else:
            raise ValueError("Unsupported report type.")

        self.da.log_report_export(ReportExportLog(manager_id, rtype, start_date, end_date, "CSV"))
        output = io.StringIO()
        if rows:
            writer = csv.DictWriter(output, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        else:
            output.write("No data available for the selected filter.\n")
        filename = f"saigonbite_{rtype.lower()}_{start_date}_{end_date}.csv"
        return output.getvalue(), filename
