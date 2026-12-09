from app.entities import RoomType
from app.repositories.room_repository import RoomTypeRepository
from app.repositories.service_repository import ExtraServiceRepository


class CatalogService:
    """Arama ve seçim ekranlarında kullanılan sabit listeler."""

    def __init__(self):
        self.room_types = RoomTypeRepository()
        self.extra_services = ExtraServiceRepository()

    def list_room_types(self):
        return [
            room_type.to_dict()
            for room_type in self.room_types.list(order_by=RoomType.base_price)
        ]

    def list_active_services(self):
        return [service.to_dict() for service in self.extra_services.list_active()]
