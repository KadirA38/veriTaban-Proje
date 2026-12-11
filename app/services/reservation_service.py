from app.entities import Guest, Reservation
from app.extensions import db
from app.repositories.guest_repository import GuestRepository
from app.repositories.reservation_repository import ReservationRepository
from app.repositories.room_repository import RoomRepository
from app.services.notification_service import NotificationService
from app.services.room_service import RoomService
from app.utils.errors import ApiError, ConflictError, NotFoundError


CANCELLABLE_STATUSES = ("pending", "confirmed")


def serialize_reservation(reservation, include_stay_details=False):
    """Rezervasyonu oda, misafir ve (varsa) konaklama bilgisiyle birlikte döner."""
    data = reservation.to_dict()
    data["nights"] = (reservation.check_out_date - reservation.check_in_date).days
    if reservation.room is not None:
        data["room_number"] = reservation.room.room_number
        if reservation.room.room_type is not None:
            data["room_type"] = reservation.room.room_type.type_name
    if reservation.guest is not None:
        data["guest_name"] = f"{reservation.guest.first_name} {reservation.guest.last_name}"

    stay = reservation.stay
    if stay is None:
        data["stay"] = None
        return data

    stay_data = stay.to_dict()
    if include_stay_details:
        stay_data["services"] = [
            {
                **item.to_dict(),
                "service_name": item.service.service_name if item.service else None,
                "line_total": float(item.unit_price * item.quantity),
            }
            for item in stay.services
        ]
        stay_data["payments"] = [payment.to_dict() for payment in stay.payments]
    data["stay"] = stay_data
    return data


class ReservationService:
    def __init__(self):
        self.reservations = ReservationRepository()
        self.guests = GuestRepository()
        self.rooms = RoomRepository()
        self.room_service = RoomService(self.rooms)

    # --- Oluşturma ---------------------------------------------------------------

    def create_reservation(
        self,
        room_id,
        check_in_date,
        check_out_date,
        guest_id=None,
        guest_details=None,
        special_requests=None,
        created_by_user_id=None,
        guest_count=1,
    ):
        """Rezervasyonu 'pending' olarak oluşturur.

        Misafir guest_id ile verilir ya da guest_details ile bulunur/oluşturulur.
        Asıl çakışma kontrolü veritabanı tetikleyicisindedir; buradaki ön kontrol
        kullanıcıya anlaşılır bir hata vermek içindir.
        """
        room = self.rooms.get(room_id)
        if room is None:
            raise NotFoundError("Room not found.")
        # Aynı kural veritabanı tetikleyicisinde de vardır; burada erken ve net hata verilir.
        if guest_count > room.room_type.capacity:
            raise ApiError("Guest count exceeds the room capacity.")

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
                guest_count=guest_count,
                special_requests=special_requests,
                status="pending",
            )
        )
        db.session.commit()
        return reservation

    # --- Listeleme ---------------------------------------------------------------

    def list_for_guest(self, guest_id, status=None):
        """Misafirin rezervasyonları; tamamlananlar geçmiş konaklamalarıdır."""
        return [
            serialize_reservation(reservation, include_stay_details=True)
            for reservation in self.reservations.search(guest_id=guest_id, status=status)
        ]

    def search(self, guest_id=None, status=None, date_from=None, date_to=None):
        return [
            serialize_reservation(reservation)
            for reservation in self.reservations.search(
                guest_id=guest_id, status=status, date_from=date_from, date_to=date_to
            )
        ]

    def get_for_user(self, reservation_id, user):
        reservation = self._get_visible(reservation_id, user)
        return serialize_reservation(reservation, include_stay_details=True)

    # --- Durum değişiklikleri ------------------------------------------------------

    def cancel(self, reservation_id, user):
        reservation = self._get_visible(reservation_id, user)
        if reservation.status not in CANCELLABLE_STATUSES:
            raise ConflictError(
                f"A reservation in '{reservation.status}' status cannot be cancelled."
            )
        reservation.status = "cancelled"
        db.session.commit()
        return serialize_reservation(reservation)

    def confirm(self, reservation_id):
        """Rezervasyonu onaylar ve misafire onay e-postası gönderir.

        E-posta onay kaydedildikten sonra gönderilir; gönderilemezse onay geri
        alınmaz, sonuç "notification" alanında bildirilir.
        """
        reservation = self._get(reservation_id)
        if reservation.status != "pending":
            raise ConflictError("Only pending reservations can be confirmed.")
        reservation.status = "confirmed"
        db.session.commit()
        notification = NotificationService().reservation_confirmed(reservation)
        return {**serialize_reservation(reservation), "notification": notification}

    # --- Yardımcılar -------------------------------------------------------------

    def _get(self, reservation_id):
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise NotFoundError("Reservation not found.")
        return reservation

    def _get_visible(self, reservation_id, user):
        """Misafir yalnızca kendi rezervasyonunu görebilir; personel hepsini."""
        reservation = self._get(reservation_id)
        if not user.is_staff and reservation.guest_id != user.guest_id:
            # Başkasının rezervasyonunun varlığını da belli etmemek için 404.
            raise NotFoundError("Reservation not found.")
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
