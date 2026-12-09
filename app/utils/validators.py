"""İstek verisini doğrulayan yardımcılar. Hatalı veri ApiError(400) fırlatır."""

from datetime import date
from decimal import Decimal, InvalidOperation

from flask import request

from app.utils.errors import ApiError


def parse_date(value):
    if not isinstance(value, str):
        return None
    try:
        parsed_date = date.fromisoformat(value)
    except ValueError:
        return None
    return parsed_date if parsed_date.isoformat() == value else None


def parse_positive_int(value):
    if isinstance(value, bool):
        return None
    try:
        parsed_value = int(value)
    except (TypeError, ValueError):
        return None
    if parsed_value < 1 or str(parsed_value) != str(value):
        return None
    return parsed_value


def get_json_body():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("A JSON request body is required.")
    return payload


def require_date(data, field):
    value = parse_date(data.get(field))
    if value is None:
        raise ApiError(f"{field} must use YYYY-MM-DD.")
    return value


def optional_date(data, field):
    if data.get(field) is None:
        return None
    return require_date(data, field)


def require_date_range(data, start_field="check_in_date", end_field="check_out_date"):
    start = require_date(data, start_field)
    end = require_date(data, end_field)
    if end <= start:
        raise ApiError(f"{end_field} must be after {start_field}.")
    return start, end


def require_id(data, field):
    value = parse_positive_int(data.get(field))
    if value is None:
        raise ApiError(f"{field} must be a positive integer.")
    return value


def optional_id(data, field):
    if data.get(field) is None:
        return None
    return require_id(data, field)


def require_text(data, field, max_length):
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ApiError(f"{field} is required.")
    value = value.strip()
    if len(value) > max_length:
        raise ApiError(f"{field} must be at most {max_length} characters.")
    return value


def optional_text(data, field, max_length):
    if data.get(field) is None:
        return None
    value = data.get(field)
    if not isinstance(value, str) or len(value) > max_length:
        raise ApiError(f"{field} must be a string of at most {max_length} characters.")
    return value.strip() or None


def require_email(data, field="email"):
    email = require_text(data, field, 254).lower()
    if "@" not in email or any(character.isspace() for character in email):
        raise ApiError(f"{field} is not a valid e-mail address.")
    return email


def require_money(data, field):
    value = data.get(field)
    if isinstance(value, bool):
        raise ApiError(f"{field} must be a non-negative number.")
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ApiError(f"{field} must be a non-negative number.") from None
    if not amount.is_finite() or amount < 0:
        raise ApiError(f"{field} must be a non-negative number.")
    return amount.quantize(Decimal("0.01"))


def require_choice(data, field, choices):
    value = data.get(field)
    if value not in choices:
        raise ApiError(f"{field} must be one of: {', '.join(choices)}.")
    return value


def require_int_range(data, field, minimum, maximum):
    value = data.get(field)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ApiError(f"{field} must be an integer.")
    if value < minimum or value > maximum:
        raise ApiError(f"{field} must be between {minimum} and {maximum}.")
    return value
