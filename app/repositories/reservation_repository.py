from sqlalchemy import select

from app.entities import Reservation
from app.repositories.base_repository import BaseRepository


class ReservationRepository(BaseRepository):
    model = Reservation

    def search(self, guest_id=None, status=None, date_from=None, date_to=None, limit=200):
        """Filtreli rezervasyon listesi (en yeni giriş tarihi önce).

        date_from/date_to verilirse bu aralıkla kesişen rezervasyonlar döner.
        """
        statement = select(Reservation)
        if guest_id is not None:
            statement = statement.where(Reservation.guest_id == guest_id)
        if status is not None:
            statement = statement.where(Reservation.status == status)
        if date_to is not None:
            statement = statement.where(Reservation.check_in_date < date_to)
        if date_from is not None:
            statement = statement.where(Reservation.check_out_date > date_from)
        statement = statement.order_by(
            Reservation.check_in_date.desc(), Reservation.reservation_id.desc()
        ).limit(limit)
        return self.session.scalars(statement).all()
