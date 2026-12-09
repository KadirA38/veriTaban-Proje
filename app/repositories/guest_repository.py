from app.entities import Guest
from app.repositories.base_repository import BaseRepository


class GuestRepository(BaseRepository):
    model = Guest

    def find_by_email(self, email):
        return self.find_one(email=email)
