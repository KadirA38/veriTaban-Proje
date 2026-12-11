from flask import Blueprint, request

from app.services.room_service import RoomService
from app.utils.errors import ApiError
from app.utils.validators import parse_positive_int, require_date_range


room_bp = Blueprint("rooms", __name__, url_prefix="/api/rooms")

MAX_SEARCH_NIGHTS = 60
MAX_GUEST_COUNT = 20


@room_bp.get("/availability")
def room_availability():
    """Tarih aralığı ve (isteğe bağlı) oda tipine göre boş odalar.

    ?guest_count= verilirse kapasitesi yetmeyen odalar elenir.
    sp_find_available_rooms stored procedure'ü üzerinden çalışır; her odaya
    gece sayısı (nights) ve sezon fiyatlarına göre toplam tutar (total_price) eklenir.
    """
    check_in_date, check_out_date = require_date_range(request.args)
    if (check_out_date - check_in_date).days > MAX_SEARCH_NIGHTS:
        raise ApiError(f"A search can cover at most {MAX_SEARCH_NIGHTS} nights.")

    room_type_value = request.args.get("room_type_id")
    room_type_id = None
    if room_type_value is not None:
        room_type_id = parse_positive_int(room_type_value)
        if room_type_id is None:
            raise ApiError("room_type_id must be a positive integer.")

    guest_count = None
    if request.args.get("guest_count") is not None:
        guest_count = parse_positive_int(request.args.get("guest_count"))
        if guest_count is None or guest_count > MAX_GUEST_COUNT:
            raise ApiError(f"guest_count must be between 1 and {MAX_GUEST_COUNT}.")

    rooms = RoomService().find_available_rooms(
        check_in_date, check_out_date, room_type_id, guest_count
    )
    return {
        "check_in_date": check_in_date.isoformat(),
        "check_out_date": check_out_date.isoformat(),
        "rooms": rooms,
    }, 200
