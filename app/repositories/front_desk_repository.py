from sqlalchemy import select

from app.entities import CleaningRecord
from app.repositories.base_repository import BaseRepository


class FrontDeskViewRepository(BaseRepository):
    """Resepsiyon ekranlarının okuduğu veritabanı görünümleri (VIEW)."""

    def today_arrivals_departures(self):
        return self.query_view(
            "vw_today_arrivals_departures", order_by="schedule_type, room_number"
        )

    def room_statuses(self):
        return self.query_view("vw_room_status_and_last_cleaning", order_by="room_number")


class CleaningRecordRepository(BaseRepository):
    model = CleaningRecord

    def search(self, status=None, limit=200):
        statement = select(CleaningRecord)
        if status is not None:
            statement = statement.where(CleaningRecord.status == status)
        statement = statement.order_by(CleaningRecord.cleaning_record_id.desc()).limit(limit)
        return self.session.scalars(statement).all()
