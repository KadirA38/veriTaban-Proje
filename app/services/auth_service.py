from flask_jwt_extended import create_access_token
from werkzeug.security import check_password_hash, generate_password_hash

from app.entities import Guest, User
from app.extensions import db
from app.repositories.guest_repository import GuestRepository
from app.repositories.user_repository import StaffRepository, UserRepository
from app.utils.errors import ApiError, ConflictError, NotFoundError


MIN_PASSWORD_LENGTH = 8


class AuthService:
    def __init__(self):
        self.users = UserRepository()
        self.staff = StaffRepository()
        self.guests = GuestRepository()

    # --- Kayıt -----------------------------------------------------------------

    def register_guest(self, password, guest_details):
        """Misafir hesabı açar.

        Aynı e-postayla resepsiyonda daha önce oluşturulmuş bir misafir kaydı
        varsa yeni misafir açılmaz, hesap o kayda bağlanır.
        """
        email = guest_details["email"]
        if len(password) < MIN_PASSWORD_LENGTH:
            raise ApiError(f"password must be at least {MIN_PASSWORD_LENGTH} characters.")
        if self.users.find_by_email(email) is not None:
            raise ConflictError("An account with this e-mail already exists.")

        guest = self.guests.find_by_email(email)
        if guest is None:
            guest = self.guests.add(Guest(**guest_details))
        elif self.users.find_by_guest_id(guest.guest_id) is not None:
            raise ConflictError("An account with this e-mail already exists.")

        user = self.users.add(
            User(
                guest_id=guest.guest_id,
                email=email,
                password_hash=generate_password_hash(password),
                role="guest",
            )
        )
        db.session.commit()
        return self._auth_response(user)

    # --- Giriş -----------------------------------------------------------------

    def login(self, email, password):
        user = self.users.find_by_email(email)
        # Kullanıcı yok / şifre yanlış ayrımı yapılmaz: hangi e-postaların kayıtlı
        # olduğu dışarıya sızmasın.
        if user is None or not check_password_hash(user.password_hash, password):
            raise ApiError("Invalid e-mail or password.", 401)
        if not user.is_active:
            raise ApiError("This account is disabled.", 403)
        return self._auth_response(user)

    def get_profile(self, user_id):
        user = self.users.get(user_id)
        if user is None:
            raise NotFoundError("User not found.")
        return self._profile(user)

    # --- Yardımcılar -----------------------------------------------------------

    def _auth_response(self, user):
        staff = self.staff.find_by_user_id(user.user_id)
        token = create_access_token(
            identity=str(user.user_id),
            additional_claims={
                "role": user.role,
                "guest_id": user.guest_id,
                "staff_id": staff.staff_id if staff else None,
            },
        )
        return {"access_token": token, "token_type": "Bearer", "user": self._profile(user)}

    def _profile(self, user):
        profile = user.to_dict()
        profile["guest"] = user.guest.to_dict() if user.guest else None
        staff = self.staff.find_by_user_id(user.user_id)
        profile["staff"] = staff.to_dict() if staff else None
        return profile
