from flask import Blueprint, request

from app.services.room_service import RoomService
from app.utils.errors import ApiError
from app.utils.validators import parse_positive_int, require_date_range


room_bp = Blueprint("rooms", __name__, url_prefix="/api/rooms")


@room_bp.get("/availability")
def room_availability():
    """Tarih aralığı ve (isteğe bağlı) oda tipine göre boş odalar.

    sp_find_available_rooms stored procedure'ü üzerinden çalışır.
    """
    check_in_date, check_out_date = require_date_range(request.args)

    room_type_value = request.args.get("room_type_id")
    room_type_id = None
    if room_type_value is not None:
        room_type_id = parse_positive_int(room_type_value)
        if room_type_id is None:
            raise ApiError("room_type_id must be a positive integer.")

    rooms = RoomService().find_available_rooms(check_in_date, check_out_date, room_type_id)
    return {
        "check_in_date": check_in_date.isoformat(),
        "check_out_date": check_out_date.isoformat(),
        "rooms": rooms,
    }, 200
