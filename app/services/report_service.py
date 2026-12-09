from app.repositories.report_repository import OperationLogRepository, ReportRepository


class ReportService:
    def __init__(self):
        self.reports = ReportRepository()
        self.logs = OperationLogRepository()

    def monthly(self, year, month):
        return self.reports.monthly_report(year, month)

    def yearly(self, year):
        """Grafik için 12 ayın raporu (her ay sp_monthly_report ile)."""
        months = [self.reports.monthly_report(year, month) for month in range(1, 13)]
        return {
            "year": year,
            "months": months,
            "total_revenue": round(sum(m["revenue"] for m in months if m), 2),
        }

    def operation_logs(self, entity_name=None, limit=100):
        return [log.to_dict() for log in self.logs.latest(entity_name, limit)]
