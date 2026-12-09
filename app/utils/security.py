"""JWT tabanlı kimlik doğrulama ve rol bazlı yetkilendirme yardımcıları.

Token içinde kullanıcı kimliği (sub) ve şu ek bilgiler taşınır:
    role      -> guest | receptionist | admin
    guest_id  -> misafir hesabıysa bağlı misafir kaydı
    staff_id  -> personel hesabıysa bağlı personel kaydı
"""

from dataclasses import dataclass
from functools import wraps

from flask_jwt_extended import get_jwt, get_jwt_identity, verify_jwt_in_request

from app.utils.errors import ApiError


STAFF_ROLES = ("receptionist", "admin")


@dataclass(frozen=True)
class CurrentUser:
    user_id: int
    role: str
    guest_id: int | None
    staff_id: int | None

    @property
    def is_staff(self):
        return self.role in STAFF_ROLES


def current_user():
    claims = get_jwt()
    return CurrentUser(
        user_id=int(get_jwt_identity()),
        role=claims.get("role"),
        guest_id=claims.get("guest_id"),
        staff_id=claims.get("staff_id"),
    )


def roles_required(*roles):
    """Geçerli bir token ister ve kullanıcının rolü verilenlerden biri olmalıdır.

    Örnek:
        @roles_required("receptionist", "admin")
        def check_in(...): ...
    """

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            if get_jwt().get("role") not in roles:
                raise ApiError("You do not have permission to perform this action.", 403)
            return view(*args, **kwargs)

        return wrapper

    return decorator


def register_jwt_handlers(jwt):
    """Token hatalarında da diğer hatalarla aynı biçimde JSON döner."""

    @jwt.unauthorized_loader
    def missing_token(reason):
        return {"error": "Authentication required. Send 'Authorization: Bearer <token>'."}, 401

    @jwt.invalid_token_loader
    def invalid_token(reason):
        return {"error": "Invalid token."}, 401

    @jwt.expired_token_loader
    def expired_token(jwt_header, jwt_payload):
        return {"error": "Token has expired. Please log in again."}, 401
