"""CRUD uç noktaları için alan tanımları ve doğrulama.

Örnek:
    ROOM_FIELDS = {
        "room_number": Field("text", max_length=12),
        "floor_number": Field("int", minimum=-5, maximum=200),
        "room_status": Field("choice", required=False, choices=ROOM_STATUSES),
    }
    data = parse_fields(payload, ROOM_FIELDS)               # POST: zorunlular kontrol edilir
    data = parse_fields(payload, ROOM_FIELDS, partial=True) # PUT: yalnızca gönderilenler
"""

from app.utils.errors import ApiError
from app.utils.validators import (
    parse_date,
    parse_positive_int,
    require_choice,
    require_int_range,
    require_money,
    require_text,
)


class Field:
    def __init__(self, kind, required=True, **options):
        self.kind = kind
        self.required = required
        self.options = options

    def parse(self, data, name):
        options = self.options
        if self.kind == "text":
            return require_text(data, name, options.get("max_length", 255))
        if self.kind == "int":
            return require_int_range(
                data, name, options.get("minimum", 0), options.get("maximum", 1_000_000)
            )
        if self.kind == "money":
            return require_money(data, name)
        if self.kind == "choice":
            return require_choice(data, name, options["choices"])
        if self.kind == "bool":
            if not isinstance(data.get(name), bool):
                raise ApiError(f"{name} must be true or false.")
            return data[name]
        if self.kind == "date":
            value = parse_date(data.get(name))
            if value is None:
                raise ApiError(f"{name} must use YYYY-MM-DD.")
            return value
        if self.kind == "id":
            value = parse_positive_int(data.get(name))
            if value is None:
                raise ApiError(f"{name} must be a positive integer.")
            return value
        raise ValueError(f"Unknown field kind: {self.kind}")


def parse_fields(payload, fields, partial=False):
    unknown = sorted(set(payload) - set(fields))
    if unknown:
        raise ApiError(f"Unknown field(s): {', '.join(unknown)}.")

    result = {}
    for name, field in fields.items():
        value = payload.get(name)
        if value is None:
            if name in payload and not field.required:
                result[name] = None  # isteğe bağlı alan temizleniyor
            elif field.required and not partial:
                raise ApiError(f"{name} is required.")
            continue
        result[name] = field.parse(payload, name)

    if partial and not result:
        raise ApiError("Send at least one field to update.")
    return result
