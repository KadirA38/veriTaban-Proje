from app.entities import Reservation
from app.repositories.base_repository import BaseRepository


class ReservationRepository(BaseRepository):
    model = Reservation
