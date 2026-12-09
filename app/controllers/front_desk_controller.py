"""Resepsiyon uç noktaları (rol: receptionist veya admin)."""

from flask import Blueprint, request

from app.entities.operations import CLEANING_STATUSES
from app.entities.reservation import PAYMENT_METHODS
from app.services.front_desk_service import FrontDeskService
from app.utils.security import current_user, roles_required
from app.utils.validators import (
    get_json_body,
    optional_id,
    optional_text,
    require_choice,
    require_id,
    require_int_range,
)


front_desk_bp = Blueprint("front_desk", __name__, url_prefix="/api")

STAFF = ("receptionist", "admin")


# --- Günlük ekranlar (VIEW) ------------------------------------------------------------


@front_desk_bp.get("/front-desk/today")
@roles_required(*STAFF)
def today_arrivals_departures():
    """vw_today_arrivals_departures görünümü: bugün giriş ve çıkış yapacaklar."""
    return FrontDeskService().today_arrivals_departures(), 200


@front_desk_bp.get("/front-desk/rooms")
@roles_required(*STAFF)
def room_statuses():
    """vw_room_status_and_last_cleaning görünümü: oda durumu ve son temizlik."""
    return {"rooms": FrontDeskService().room_statuses()}, 200


# --- Giriş / çıkış ---------------------------------------------------------------


@front_desk_bp.post("/reservations/<int:reservation_id>/check-in")
@roles_required(*STAFF)
def check_in(reservation_id):
    return FrontDeskService().check_in(reservation_id, current_user().staff_id), 200


@front_desk_bp.post("/reservations/<int:reservation_id>/check-out")
@roles_required(*STAFF)
def check_out(reservation_id):
    """Gövde: {"payment_method": "cash" | "card" | "transfer"}"""
    payload = get_json_body()
    payment_method = require_choice(payload, "payment_method", PAYMENT_METHODS)
    return (
        FrontDeskService().check_out(reservation_id, payment_method, current_user().staff_id),
        200,
    )


# --- Konaklama hesabı ve ek hizmetler --------------------------------------------------------


@front_desk_bp.get("/stays/<int:stay_id>")
@roles_required(*STAFF)
def get_stay(stay_id):
    return FrontDeskService().get_stay(stay_id), 200


@front_desk_bp.post("/stays/<int:stay_id>/services")
@roles_required(*STAFF)
def add_stay_service(stay_id):
    """Gövde: {"service_id": 1, "quantity": 2}"""
    payload = get_json_body()
    service_id = require_id(payload, "service_id")
    quantity = 1
    if payload.get("quantity") is not None:
        quantity = require_int_range(payload, "quantity", 1, 100)
    item = FrontDeskService().add_service(
        stay_id, service_id, quantity, current_user().staff_id
    )
    return item, 201


# --- Temizlik ------------------------------------------------------------------------


@front_desk_bp.get("/front-desk/cleaning")
@roles_required(*STAFF)
def list_cleaning():
    status = None
    if request.args.get("status") is not None:
        status = require_choice(request.args, "status", CLEANING_STATUSES)
    return {"cleaning_records": FrontDeskService().list_cleaning(status)}, 200


@front_desk_bp.post("/front-desk/cleaning/<int:cleaning_record_id>/complete")
@roles_required(*STAFF)
def complete_cleaning(cleaning_record_id):
    """Gövde (isteğe bağlı): {"staff_id": 3, "notes": "..."}"""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        payload = {}
    record = FrontDeskService().complete_cleaning(
        cleaning_record_id,
        staff_id=optional_id(payload, "staff_id"),
        notes=optional_text(payload, "notes", 500),
    )
    return record, 200


# --- Misafir arama -------------------------------------------------------------------


@front_desk_bp.get("/guests")
@roles_required(*STAFF)
def search_guests():
    """?search=ayse  (ad, soyad, e-posta veya kimlik no)"""
    term = (request.args.get("search") or "").strip()[:100]
    return {"guests": FrontDeskService().search_guests(term)}, 200
