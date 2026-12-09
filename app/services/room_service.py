from app.repositories.room_repository import RoomRepository


class RoomService:
    def __init__(self, room_repository=None):
        self.rooms = room_repository or RoomRepository()

    def find_available_rooms(self, check_in_date, check_out_date, room_type_id=None):
        return self.rooms.find_available(check_in_date, check_out_date, room_type_id)

    def is_room_available(self, room_id, check_in_date, check_out_date):
        available_rooms = self.rooms.find_available(check_in_date, check_out_date)
        return any(int(room["room_id"]) == room_id for room in available_rooms)
