from app.entities import Guest, Reservation
from app.extensions import db
from app.repositories.guest_repository import GuestRepository
from app.repositories.reservation_repository import ReservationRepository
from app.repositories.room_repository import RoomRepository
from app.services.room_service import RoomService
from app.utils.errors import ApiError, ConflictError, NotFoundError


class ReservationService:
    def __init__(self):
        self.reservations = ReservationRepository()
        self.guests = GuestRepository()
        self.rooms = RoomRepository()
        self.room_service = RoomService(self.rooms)

    def create_reservation(
        self,
        room_id,
        check_in_date,
        check_out_date,
        guest_id=None,
        guest_details=None,
        special_requests=None,
        created_by_user_id=None,
    ):
        """Rezervasyonu 'pending' olarak oluşturur.

        Misafir guest_id ile verilir ya da guest_details ile bulunur/oluşturulur.
        Asıl çakışma kontrolü veritabanı tetikleyicisindedir; buradaki ön kontrol
        kullanıcıya anlaşılır bir hata vermek içindir.
        """
        if self.rooms.get(room_id) is None:
            raise NotFoundError("Room not found.")

        guest = self._resolve_guest(guest_id, guest_details)

        if not self.room_service.is_room_available(room_id, check_in_date, check_out_date):
            raise ConflictError("Room is not available for the selected dates.")

        reservation = self.reservations.add(
            Reservation(
                guest_id=guest.guest_id,
                room_id=room_id,
                created_by_user_id=created_by_user_id,
                check_in_date=check_in_date,
                check_out_date=check_out_date,
                special_requests=special_requests,
                status="pending",
            )
        )
        db.session.commit()
        return reservation

    def _resolve_guest(self, guest_id, guest_details):
        if guest_id is not None:
            guest = self.guests.get(guest_id)
            if guest is None:
                raise NotFoundError("Guest not found.")
            return guest

        if guest_details is None:
            raise ApiError("Provide guest_id or guest details.")

        guest = self.guests.find_by_email(guest_details["email"])
        if guest is not None:
            return guest
        return self.guests.add(Guest(**guest_details))
