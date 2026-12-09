from datetime import date

from app.entities import StayService
from app.extensions import db
from app.repositories.front_desk_repository import (
    CleaningRecordRepository,
    FrontDeskViewRepository,
)
from app.repositories.guest_repository import GuestRepository
from app.repositories.reservation_repository import ReservationRepository
from app.repositories.service_repository import ExtraServiceRepository
from app.repositories.stay_repository import (
    PaymentRepository,
    StayRepository,
    StayServiceRepository,
)
from app.repositories.user_repository import StaffRepository
from app.services.reservation_service import serialize_reservation
from app.utils.errors import ApiError, ConflictError, NotFoundError


class FrontDeskService:
    """Resepsiyon işlemleri: giriş/çıkış, ek hizmet, ödeme ve temizlik takibi."""

    def __init__(self):
        self.reservations = ReservationRepository()
        self.stays = StayRepository()
        self.stay_services = StayServiceRepository()
        self.payments = PaymentRepository()
        self.extra_services = ExtraServiceRepository()
        self.views = FrontDeskViewRepository()
        self.cleaning = CleaningRecordRepository()
        self.guests = GuestRepository()
        self.staff = StaffRepository()

    # --- Görünümler (VIEW) -------------------------------------------------------

    def today_arrivals_departures(self):
        rows = self.views.today_arrivals_departures()
        return {
            "date": date.today().isoformat(),
            "arrivals": [row for row in rows if row["schedule_type"] == "arrival"],
            "departures": [row for row in rows if row["schedule_type"] == "departure"],
        }

    def room_statuses(self):
        return self.views.room_statuses()

    # --- Check-in ----------------------------------------------------------------

    def check_in(self, reservation_id, staff_id):
        """Rezervasyonu 'checked_in' yapar.

        Konaklama kaydının açılması ve odanın 'occupied' olması veritabanı
        tetikleyicisi (trg_reservations_after_update) tarafından yapılır.
        """
        reservation = self._get_reservation(reservation_id)
        if reservation.status != "confirmed":
            raise ConflictError("Only confirmed reservations can be checked in.")
        today = date.today()
        if not reservation.check_in_date <= today < reservation.check_out_date:
            raise ConflictError(
                "Check-in is only possible between the reservation's check-in "
                "and check-out dates."
            )

        reservation.status = "checked_in"
        db.session.flush()

        stay = self.stays.find_by_reservation(reservation_id)
        if stay is not None:
            stay.checked_in_by_staff_id = staff_id
        db.session.commit()
        return serialize_reservation(self._get_reservation(reservation_id))

    # --- Konaklama ve ek hizmetler -----------------------------------------------------

    def get_stay(self, stay_id):
        stay = self._get_stay(stay_id)
        data = serialize_reservation(stay.reservation, include_stay_details=True)
        if stay.status == "active":
            # Henüz kapanmamış hesabın güncel tutarı stored procedure ile hesaplanır.
            data["stay"]["current_total"] = float(self.stays.calculate_total(stay_id))
        else:
            data["stay"]["current_total"] = float(stay.total_amount)
        return data

    def add_service(self, stay_id, service_id, quantity, staff_id):
        stay = self._get_stay(stay_id)
        if stay.status != "active":
            raise ConflictError("Services can only be added to an active stay.")
        service = self.extra_services.get(service_id)
        if service is None or not service.is_active:
            raise NotFoundError("Extra service not found.")

        item = self.stay_services.add(
            StayService(
                stay_id=stay_id,
                service_id=service_id,
                quantity=quantity,
                # Fatura geçmişi bozulmasın diye işlem anındaki fiyat saklanır.
                unit_price=service.unit_price,
                added_by_staff_id=staff_id,
            )
        )
        db.session.commit()
        data = item.to_dict()
        data["service_name"] = service.service_name
        data["line_total"] = float(item.unit_price * item.quantity)
        return data

    # --- Check-out (TRANSACTION) ---------------------------------------------------

    def check_out(self, reservation_id, payment_method, staff_id):
        """sp_check_out prosedürünü çağırır: konaklama kapatılır, toplam tutar
        hesaplanır, ödeme kaydedilir ve rezervasyon tamamlanır. Bunların hepsi
        tek transaction'dadır; bir adım başarısız olursa hiçbiri kalıcı olmaz.
        Oda durumu tetikleyici ile 'cleaning' olur ve temizlik kaydı açılır."""
        reservation = self._get_reservation(reservation_id)
        if reservation.status != "checked_in":
            raise ConflictError("Only checked-in reservations can be checked out.")

        total = self.stays.check_out(reservation_id, payment_method)

        # Prosedür kendi transaction'ını commit ettiği için ORM önbelleği yenilenir.
        db.session.expire_all()
        stay = self.stays.find_by_reservation(reservation_id)
        if stay is not None:
            stay.checked_out_by_staff_id = staff_id
            db.session.commit()

        payment = self.payments.latest_for_stay(stay.stay_id) if stay else None
        result = serialize_reservation(self._get_reservation(reservation_id), True)
        result["total_amount"] = float(total) if total is not None else None
        result["payment"] = payment.to_dict() if payment else None
        return result

    # --- Temizlik ----------------------------------------------------------------

    def list_cleaning(self, status=None):
        records = []
        for record in self.cleaning.search(status=status):
            data = record.to_dict()
            data["room_number"] = record.room.room_number if record.room else None
            records.append(data)
        return records

    def complete_cleaning(self, cleaning_record_id, staff_id=None, notes=None):
        """Temizliği tamamlar. Tetikleyiciler bitiş zamanını yazar ve oda
        'cleaning' durumundaysa yeniden 'available' yapar."""
        record = self.cleaning.get(cleaning_record_id)
        if record is None:
            raise NotFoundError("Cleaning record not found.")
        if record.status == "completed":
            raise ConflictError("This cleaning record is already completed.")
        if staff_id is not None:
            staff = self.staff.get(staff_id)
            if staff is None:
                raise NotFoundError("Staff member not found.")
            if staff.job_title != "housekeeping":
                raise ApiError("Cleaning can only be assigned to housekeeping staff.")
            record.staff_id = staff_id
        if notes is not None:
            record.notes = notes
        record.status = "completed"
        db.session.commit()
        return record.to_dict()

    # --- Misafir arama ---------------------------------------------------------------

    def search_guests(self, term):
        return [guest.to_dict() for guest in self.guests.search(term)]

    # --- Yardımcılar -------------------------------------------------------------

    def _get_reservation(self, reservation_id):
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise NotFoundError("Reservation not found.")
        return reservation

    def _get_stay(self, stay_id):
        stay = self.stays.get(stay_id)
        if stay is None:
            raise NotFoundError("Stay not found.")
        return stay
