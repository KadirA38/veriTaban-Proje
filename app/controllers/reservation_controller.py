from flask import Blueprint, request

from app.entities.reservation import RESERVATION_STATUSES
from app.services.reservation_service import ReservationService
from app.utils.errors import ApiError
from app.utils.security import current_user, roles_required
from app.utils.validators import (
    get_json_body,
    optional_date,
    optional_id,
    optional_text,
    require_choice,
    require_date_range,
    require_email,
    require_id,
    require_int_range,
    require_text,
)


reservation_bp = Blueprint("reservations", __name__, url_prefix="/api/reservations")


def _parse_guest_details(payload):
    guest = payload.get("guest")
    if not isinstance(guest, dict):
        raise ApiError("Provide guest_id or guest details.")
    return {
        "first_name": require_text(guest, "first_name", 100),
        "last_name": require_text(guest, "last_name", 100),
        "email": require_email(guest),
        "phone": optional_text(guest, "phone", 32),
    }


@reservation_bp.post("")
@roles_required("guest", "receptionist", "admin")
def create_reservation():
    """Rezervasyon oluşturur.

    Misafir yalnızca kendi adına rezervasyon yapar (misafir bilgisi token'dan alınır).
    Resepsiyon/yönetici guest_id ya da yeni misafir bilgisi (guest) gönderir.
    """
    payload = get_json_body()
    user = current_user()

    room_id = require_id(payload, "room_id")
    check_in_date, check_out_date = require_date_range(payload)
    special_requests = optional_text(payload, "special_requests", 1000)
    guest_count = 1
    if payload.get("guest_count") is not None:
        guest_count = require_int_range(payload, "guest_count", 1, 20)

    if user.role == "guest":
        if payload.get("guest_id") is not None or payload.get("guest") is not None:
            raise ApiError("Guests can only book for themselves; omit guest_id and guest.")
        if user.guest_id is None:
            raise ApiError("This account is not linked to a guest record.", 403)
        guest_id, guest_details = user.guest_id, None
    else:
        guest_id = optional_id(payload, "guest_id")
        if guest_id is not None and payload.get("guest") is not None:
            raise ApiError("Provide either guest_id or guest, not both.")
        guest_details = None if guest_id is not None else _parse_guest_details(payload)

    reservation = ReservationService().create_reservation(
        room_id=room_id,
        check_in_date=check_in_date,
        check_out_date=check_out_date,
        guest_id=guest_id,
        guest_details=guest_details,
        special_requests=special_requests,
        created_by_user_id=user.user_id,
        guest_count=guest_count,
    )
    return reservation.to_dict(), 201


def _optional_status(args):
    if args.get("status") is None:
        return None
    return require_choice(args, "status", RESERVATION_STATUSES)


@reservation_bp.get("")
@roles_required("receptionist", "admin")
def list_reservations():
    """Personel için filtreli liste: ?status=&guest_id=&date_from=&date_to="""
    args = request.args
    reservations = ReservationService().search(
        guest_id=optional_id(args, "guest_id"),
        status=_optional_status(args),
        date_from=optional_date(args, "date_from"),
        date_to=optional_date(args, "date_to"),
    )
    return {"reservations": reservations}, 200


@reservation_bp.get("/my")
@roles_required("guest")
def my_reservations():
    """Misafirin kendi rezervasyonları. ?status=completed geçmiş konaklamaları verir
    (konaklama tutarı, alınan ek hizmetler ve ödemelerle birlikte)."""
    user = current_user()
    if user.guest_id is None:
        raise ApiError("This account is not linked to a guest record.", 403)
    reservations = ReservationService().list_for_guest(
        user.guest_id, status=_optional_status(request.args)
    )
    return {"reservations": reservations}, 200


@reservation_bp.get("/<int:reservation_id>")
@roles_required("guest", "receptionist", "admin")
def get_reservation(reservation_id):
    return ReservationService().get_for_user(reservation_id, current_user()), 200


@reservation_bp.post("/<int:reservation_id>/cancel")
@roles_required("guest", "receptionist", "admin")
def cancel_reservation(reservation_id):
    """Beklemede veya onaylı rezervasyonu iptal eder. Misafir yalnızca kendisininkini."""
    return ReservationService().cancel(reservation_id, current_user()), 200


@reservation_bp.post("/<int:reservation_id>/confirm")
@roles_required("receptionist", "admin")
def confirm_reservation(reservation_id):
    return ReservationService().confirm(reservation_id), 200
