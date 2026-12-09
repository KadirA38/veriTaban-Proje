from werkzeug.security import generate_password_hash

from app.entities import User
from app.extensions import db
from app.repositories.user_repository import StaffRepository, UserRepository
from app.services.auth_service import MIN_PASSWORD_LENGTH
from app.utils.errors import ApiError, ConflictError, NotFoundError


# Personelin görevine göre giriş hesabının rolü. Kat görevlileri sisteme girmez.
ROLE_BY_JOB_TITLE = {"receptionist": "receptionist", "manager": "admin"}


class StaffService:
    def __init__(self):
        self.staff = StaffRepository()
        self.users = UserRepository()

    def create_account(self, staff_id, email, password):
        """Personele giriş hesabı açar; rol görevden belirlenir."""
        staff = self.staff.get(staff_id)
        if staff is None:
            raise NotFoundError("Staff member not found.")
        role = ROLE_BY_JOB_TITLE.get(staff.job_title)
        if role is None:
            raise ApiError("Housekeeping staff do not need a login account.")
        if staff.user_id is not None:
            raise ConflictError("This staff member already has an account.")
        if len(password) < MIN_PASSWORD_LENGTH:
            raise ApiError(f"password must be at least {MIN_PASSWORD_LENGTH} characters.")
        if self.users.find_by_email(email) is not None:
            raise ConflictError("An account with this e-mail already exists.")

        user = self.users.add(
            User(email=email, password_hash=generate_password_hash(password), role=role)
        )
        staff.user_id = user.user_id
        db.session.commit()
        return {"user": user.to_dict(), "staff": staff.to_dict()}
