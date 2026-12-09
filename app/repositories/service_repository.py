from app.entities import ExtraService
from app.repositories.base_repository import BaseRepository


class ExtraServiceRepository(BaseRepository):
    model = ExtraService

    def list_active(self):
        return self.list(order_by=ExtraService.service_name, is_active=True)
