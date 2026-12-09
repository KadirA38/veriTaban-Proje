from sqlalchemy import select

from app.entities import OperationLog
from app.repositories.base_repository import BaseRepository


class ReportRepository(BaseRepository):
    def monthly_report(self, year, month):
        """sp_monthly_report: aylık doluluk oranı ve gelir."""
        rows = self.call_procedure("sp_monthly_report", {"year": year, "month": month})
        return rows[0] if rows else None


class OperationLogRepository(BaseRepository):
    model = OperationLog

    def latest(self, entity_name=None, limit=100):
        statement = select(OperationLog)
        if entity_name is not None:
            statement = statement.where(OperationLog.entity_name == entity_name)
        statement = statement.order_by(OperationLog.operation_log_id.desc()).limit(limit)
        return self.session.scalars(statement).all()
