"""Yönetici uç noktaları (rol: admin).

CRUD:   /api/admin/<kaynak>          GET (liste), POST (ekle)
        /api/admin/<kaynak>/<id>     GET, PUT (kısmi güncelleme), DELETE
Kaynaklar: room-types, rooms, seasonal-prices, extra-services, staff
"""

from datetime import date

from flask import Blueprint, request

from app.entities.person import STAFF_JOB_TITLES
from app.entities.room import ROOM_STATUSES
from app.repositories.room_repository import (
    RoomRepository,
    RoomTypeRepository,
    SeasonalPriceRepository,
)
from app.repositories.service_repository import ExtraServiceRepository
from app.repositories.user_repository import StaffRepository
from app.services.crud_service import CrudService
from app.services.report_service import ReportService
from app.services.staff_service import StaffService
from app.utils.errors import ApiError
from app.utils.fields import Field, parse_fields
from app.utils.security import roles_required
from app.utils.validators import get_json_body, parse_positive_int, require_email


admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


# --- CRUD kaynakları ------------------------------------------------------------------

CRUD_RESOURCES = {
    "room-types": {
        "label": "Room type",
        "repository": RoomTypeRepository,
        "fields": {
            "type_name": Field("text", max_length=80),
            "description": Field("text", required=False, max_length=500),
            "capacity": Field("int", minimum=1, maximum=20),
            "base_price": Field("money"),
        },
    },
    "rooms": {
        "label": "Room",
        "repository": RoomRepository,
        "fields": {
            "room_number": Field("text", max_length=12),
            "room_type_id": Field("id"),
            "floor_number": Field("int", minimum=-5, maximum=200),
            "room_status": Field("choice", required=False, choices=ROOM_STATUSES),
        },
    },
    "seasonal-prices": {
        "label": "Seasonal price",
        "repository": SeasonalPriceRepository,
        "fields": {
            "room_type_id": Field("id"),
            "season_name": Field("text", max_length=80),
            "valid_from": Field("date"),
            "valid_to": Field("date"),
            "nightly_rate": Field("money"),
        },
    },
    "extra-services": {
        "label": "Extra service",
        "repository": ExtraServiceRepository,
        "fields": {
            "service_name": Field("text", max_length=100),
            "description": Field("text", required=False, max_length=500),
            "unit_price": Field("money"),
            "is_active": Field("bool", required=False),
        },
    },
    "staff": {
        "label": "Staff member",
        "repository": StaffRepository,
        "fields": {
            "first_name": Field("text", max_length=100),
            "last_name": Field("text", max_length=100),
            "job_title": Field("choice", choices=STAFF_JOB_TITLES),
            "hired_at": Field("date"),
            "is_active": Field("bool", required=False),
        },
    },
}


def _register_crud(resource, config):
    endpoint = resource.replace("-", "_")
    fields = config["fields"]

    def service():
        return CrudService(config["repository"](), config["label"])

    @roles_required("admin")
    def list_items():
        return {endpoint: service().list()}, 200

    @roles_required("admin")
    def create_item():
        data = parse_fields(get_json_body(), fields)
        return service().create(data), 201

    @roles_required("admin")
    def get_item(entity_id):
        return service().get(entity_id), 200

    @roles_required("admin")
    def update_item(entity_id):
        data = parse_fields(get_json_body(), fields, partial=True)
        return service().update(entity_id, data), 200

    @roles_required("admin")
    def delete_item(entity_id):
        service().delete(entity_id)
        return "", 204

    base = f"/{resource}"
    admin_bp.add_url_rule(base, f"{endpoint}_list", list_items, methods=["GET"])
    admin_bp.add_url_rule(base, f"{endpoint}_create", create_item, methods=["POST"])
    item = f"{base}/<int:entity_id>"
    admin_bp.add_url_rule(item, f"{endpoint}_get", get_item, methods=["GET"])
    admin_bp.add_url_rule(item, f"{endpoint}_update", update_item, methods=["PUT"])
    admin_bp.add_url_rule(item, f"{endpoint}_delete", delete_item, methods=["DELETE"])


for _resource, _config in CRUD_RESOURCES.items():
    _register_crud(_resource, _config)


# --- Personel hesabı ------------------------------------------------------------------


@admin_bp.post("/staff/<int:staff_id>/account")
@roles_required("admin")
def create_staff_account(staff_id):
    """Resepsiyon veya yönetici personeline giriş hesabı açar.
    Gövde: {"email": "...", "password": "..."}"""
    payload = get_json_body()
    password = payload.get("password")
    if not isinstance(password, str) or not password or len(password) > 128:
        raise ApiError("password is required (at most 128 characters).")
    result = StaffService().create_account(staff_id, require_email(payload), password)
    return result, 201


# --- Raporlar ve loglar ------------------------------------------------------------------


def _int_arg(name, default, minimum, maximum):
    value = request.args.get(name)
    if value is None:
        return default
    parsed = parse_positive_int(value)
    if parsed is None or not minimum <= parsed <= maximum:
        raise ApiError(f"{name} must be an integer between {minimum} and {maximum}.")
    return parsed


@admin_bp.get("/reports/monthly")
@roles_required("admin")
def monthly_report():
    """sp_monthly_report: ?year=2026&month=11 (varsayılan: bu ay)."""
    today = date.today()
    year = _int_arg("year", today.year, 2000, 2100)
    month = _int_arg("month", today.month, 1, 12)
    return ReportService().monthly(year, month), 200


@admin_bp.get("/reports/yearly")
@roles_required("admin")
def yearly_report():
    """12 ayın doluluk ve geliri (grafik için): ?year=2026"""
    year = _int_arg("year", date.today().year, 2000, 2100)
    return ReportService().yearly(year), 200


@admin_bp.get("/logs")
@roles_required("admin")
def operation_logs():
    """Tetikleyicilerin yazdığı işlem geçmişi: ?entity=reservations|payments&limit=50"""
    entity = request.args.get("entity")
    if entity is not None and entity not in ("reservations", "payments"):
        raise ApiError("entity must be one of: reservations, payments.")
    limit = _int_arg("limit", 100, 1, 500)
    return {"logs": ReportService().operation_logs(entity, limit)}, 200
