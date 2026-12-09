from app.entities import Room, RoomType, SeasonalPrice
from app.repositories.base_repository import BaseRepository


class RoomTypeRepository(BaseRepository):
    model = RoomType


class RoomRepository(BaseRepository):
    model = Room

    def find_available(self, check_in_date, check_out_date, room_type_id=None):
        """sp_find_available_rooms prosedürü ile boş odaları getirir."""
        return self.call_procedure(
            "sp_find_available_rooms",
            {
                "check_in_date": check_in_date,
                "check_out_date": check_out_date,
                "room_type_id": room_type_id,
            },
        )


class SeasonalPriceRepository(BaseRepository):
    model = SeasonalPrice
