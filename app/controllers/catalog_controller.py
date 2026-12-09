from flask import Blueprint

from app.services.catalog_service import CatalogService
from app.utils.security import roles_required


catalog_bp = Blueprint("catalog", __name__, url_prefix="/api")


@catalog_bp.get("/room-types")
def list_room_types():
    """Herkese açık: boş oda arama ekranındaki oda tipi seçimi için."""
    return {"room_types": CatalogService().list_room_types()}, 200


@catalog_bp.get("/extra-services")
@roles_required("receptionist", "admin")
def list_extra_services():
    """Resepsiyonun konaklamaya ekleyebileceği aktif ek hizmetler."""
    return {"extra_services": CatalogService().list_active_services()}, 200
