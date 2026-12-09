from app.entities.base import BigId, SerializerMixin
from app.extensions import db


ROOM_STATUSES = ("available", "occupied", "cleaning", "maintenance")


class RoomType(SerializerMixin, db.Model):
    """OdaTipi: standart, deluxe, suit vb."""

    __tablename__ = "room_types"

    room_type_id = db.Column(BigId, primary_key=True)
    type_name = db.Column(db.String(80), nullable=False, unique=True)
    description = db.Column(db.String(500))
    capacity = db.Column(db.SmallInteger, nullable=False)
    base_price = db.Column(db.Numeric(12, 2), nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())

    rooms = db.relationship("Room", back_populates="room_type")
    seasonal_prices = db.relationship("SeasonalPrice", back_populates="room_type")


class Room(SerializerMixin, db.Model):
    """Oda: numara, kat, tip ve güncel durum."""

    __tablename__ = "rooms"

    room_id = db.Column(BigId, primary_key=True)
    room_number = db.Column(db.String(12), nullable=False, unique=True)
    room_type_id = db.Column(
        BigId, db.ForeignKey("room_types.room_type_id"), nullable=False
    )
    floor_number = db.Column(db.SmallInteger, nullable=False)
    room_status = db.Column(
        db.Enum(*ROOM_STATUSES, name="room_status"),
        nullable=False,
        default="available",
    )
    created_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())

    room_type = db.relationship("RoomType", back_populates="rooms")

    def to_dict(self):
        data = super().to_dict()
        if self.room_type is not None:
            data["type_name"] = self.room_type.type_name
        return data


class SeasonalPrice(SerializerMixin, db.Model):
    """SezonFiyati: oda tipinin belirli tarih aralığındaki gecelik fiyatı."""

    __tablename__ = "seasonal_prices"

    seasonal_price_id = db.Column(BigId, primary_key=True)
    room_type_id = db.Column(
        BigId, db.ForeignKey("room_types.room_type_id"), nullable=False
    )
    season_name = db.Column(db.String(80), nullable=False)
    valid_from = db.Column(db.Date, nullable=False)
    valid_to = db.Column(db.Date, nullable=False)
    nightly_rate = db.Column(db.Numeric(12, 2), nullable=False)
    currency = db.Column(db.String(3), nullable=False, default="TRY")
    created_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())

    room_type = db.relationship("RoomType", back_populates="seasonal_prices")
