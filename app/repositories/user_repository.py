from app.entities import Staff, User
from app.repositories.base_repository import BaseRepository


class UserRepository(BaseRepository):
    model = User

    def find_by_email(self, email):
        return self.find_one(email=email)

    def find_by_guest_id(self, guest_id):
        return self.find_one(guest_id=guest_id)


class StaffRepository(BaseRepository):
    model = Staff

    def find_by_user_id(self, user_id):
        return self.find_one(user_id=user_id)
