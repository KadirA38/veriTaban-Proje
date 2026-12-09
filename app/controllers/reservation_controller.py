from flask import Blueprint

from app.services.reservation_service import ReservationService
from app.utils.errors import ApiError
from app.utils.security import current_user, roles_required
from app.utils.validators import (
    get_json_body,
    optional_id,
    optional_text,
    require_date_range,
    require_email,
    require_id,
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
    )
    return reservation.to_dict(), 201
