from datetime import date, datetime
from decimal import Decimal

from app.extensions import db


# MySQL'de BIGINT UNSIGNED olan anahtarlar; SQLite testlerinde otomatik artan
# INTEGER olarak davranması için varyant tanımlanır.
BigId = db.BigInteger().with_variant(db.Integer(), "sqlite")


class SerializerMixin:
    """Entity'yi JSON'a uygun sözlüğe çevirir."""

    hidden_fields = frozenset()

    def to_dict(self):
        data = {}
        for column in self.__table__.columns:
            if column.key in self.hidden_fields:
                continue
            value = getattr(self, column.key)
            if isinstance(value, (date, datetime)):
                value = value.isoformat()
            elif isinstance(value, Decimal):
                value = float(value)
            data[column.key] = value
        return data
