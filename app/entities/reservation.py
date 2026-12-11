from app.entities.base import BigId, SerializerMixin
from app.extensions import db


RESERVATION_STATUSES = ("pending", "confirmed", "checked_in", "completed", "cancelled")
STAY_STATUSES = ("active", "completed")
PAYMENT_METHODS = ("cash", "card", "transfer")
PAYMENT_STATUSES = ("pending", "paid", "refunded", "failed")


class Reservation(SerializerMixin, db.Model):
    """Rezervasyon. Çakışma kontrolü veritabanındaki tetikleyicidedir."""

    __tablename__ = "reservations"

    reservation_id = db.Column(BigId, primary_key=True)
    guest_id = db.Column(BigId, db.ForeignKey("guests.guest_id"), nullable=False)
    room_id = db.Column(BigId, db.ForeignKey("rooms.room_id"), nullable=False)
    created_by_user_id = db.Column(BigId, db.ForeignKey("users.user_id"))
    check_in_date = db.Column(db.Date, nullable=False)
    check_out_date = db.Column(db.Date, nullable=False)
    guest_count = db.Column(db.SmallInteger, nullable=False, default=1)
    status = db.Column(
        db.Enum(*RESERVATION_STATUSES, name="reservation_status"),
        nullable=False,
        default="pending",
    )
    special_requests = db.Column(db.String(1000))
    created_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())

    guest = db.relationship("Guest")
    room = db.relationship("Room")
    stay = db.relationship("Stay", back_populates="reservation", uselist=False)


class Stay(SerializerMixin, db.Model):
    """Konaklama: rezervasyonun gerçekleşen giriş/çıkışı."""

    __tablename__ = "stays"

    stay_id = db.Column(BigId, primary_key=True)
    reservation_id = db.Column(
        BigId,
        db.ForeignKey("reservations.reservation_id"),
        nullable=False,
        unique=True,
    )
    checked_in_by_staff_id = db.Column(BigId, db.ForeignKey("staff.staff_id"))
    checked_out_by_staff_id = db.Column(BigId, db.ForeignKey("staff.staff_id"))
    # Gerçek giriş/çıkış anı (tarih + saat)
    actual_check_in = db.Column(db.DateTime, nullable=False)
    actual_check_out = db.Column(db.DateTime)
    status = db.Column(
        db.Enum(*STAY_STATUSES, name="stay_status"), nullable=False, default="active"
    )
    total_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    created_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())

    reservation = db.relationship("Reservation", back_populates="stay")
    services = db.relationship("StayService", back_populates="stay")
    payments = db.relationship("Payment", back_populates="stay")


class ExtraService(SerializerMixin, db.Model):
    """EkHizmet: kahvaltı, spa, otopark vb."""

    __tablename__ = "extra_services"

    service_id = db.Column(BigId, primary_key=True)
    service_name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.String(500))
    unit_price = db.Column(db.Numeric(12, 2), nullable=False)
    currency = db.Column(db.String(3), nullable=False, default="TRY")
    is_active = db.Column(db.Boolean, nullable=False, default=True)


class StayService(SerializerMixin, db.Model):
    """KonaklamaHizmeti: konaklama sırasında alınan ek hizmet."""

    __tablename__ = "stay_services"

    stay_service_id = db.Column(BigId, primary_key=True)
    stay_id = db.Column(BigId, db.ForeignKey("stays.stay_id"), nullable=False)
    service_id = db.Column(
        BigId, db.ForeignKey("extra_services.service_id"), nullable=False
    )
    quantity = db.Column(db.SmallInteger, nullable=False, default=1)
    # Hizmet fiyatı sonradan değişse de faturanın bozulmaması için işlem anındaki fiyat.
    unit_price = db.Column(db.Numeric(12, 2), nullable=False)
    added_by_staff_id = db.Column(BigId, db.ForeignKey("staff.staff_id"))
    added_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())

    stay = db.relationship("Stay", back_populates="services")
    service = db.relationship("ExtraService")


class Payment(SerializerMixin, db.Model):
    """Odeme."""

    __tablename__ = "payments"

    payment_id = db.Column(BigId, primary_key=True)
    stay_id = db.Column(BigId, db.ForeignKey("stays.stay_id"), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    currency = db.Column(db.String(3), nullable=False, default="TRY")
    payment_method = db.Column(
        db.Enum(*PAYMENT_METHODS, name="payment_method"), nullable=False
    )
    payment_status = db.Column(
        db.Enum(*PAYMENT_STATUSES, name="payment_status"),
        nullable=False,
        default="pending",
    )
    paid_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())

    stay = db.relationship("Stay", back_populates="payments")
