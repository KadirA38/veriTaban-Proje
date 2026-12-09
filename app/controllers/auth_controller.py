from flask import Blueprint
from flask_jwt_extended import jwt_required

from app.services.auth_service import AuthService
from app.utils.errors import ApiError
from app.utils.security import current_user
from app.utils.validators import (
    get_json_body,
    optional_date,
    optional_text,
    require_email,
    require_text,
)


auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _require_password(payload):
    password = payload.get("password")
    if not isinstance(password, str) or not password:
        raise ApiError("password is required.")
    if len(password) > 128:
        raise ApiError("password must be at most 128 characters.")
    return password


@auth_bp.post("/register")
def register():
    """Misafir kaydı. Personel hesaplarını yönetici açar."""
    payload = get_json_body()
    guest_details = {
        "first_name": require_text(payload, "first_name", 100),
        "last_name": require_text(payload, "last_name", 100),
        "email": require_email(payload),
        "phone": optional_text(payload, "phone", 32),
        "identity_number": optional_text(payload, "identity_number", 20),
        "date_of_birth": optional_date(payload, "date_of_birth"),
    }
    result = AuthService().register_guest(_require_password(payload), guest_details)
    return result, 201


@auth_bp.post("/login")
def login():
    payload = get_json_body()
    email = require_email(payload)
    return AuthService().login(email, _require_password(payload)), 200


@auth_bp.get("/me")
@jwt_required()
def me():
    return AuthService().get_profile(current_user().user_id), 200
