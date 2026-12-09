from app.entities.base import BigId, SerializerMixin
from app.extensions import db


CLEANING_STATUSES = ("pending", "in_progress", "completed")


class CleaningRecord(SerializerMixin, db.Model):
    """TemizlikKaydi."""

    __tablename__ = "cleaning_records"

    cleaning_record_id = db.Column(BigId, primary_key=True)
    room_id = db.Column(BigId, db.ForeignKey("rooms.room_id"), nullable=False)
    reservation_id = db.Column(BigId, db.ForeignKey("reservations.reservation_id"))
    staff_id = db.Column(BigId, db.ForeignKey("staff.staff_id"))
    status = db.Column(
        db.Enum(*CLEANING_STATUSES, name="cleaning_status"),
        nullable=False,
        default="pending",
    )
    notes = db.Column(db.String(500))
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())

    room = db.relationship("Room")


class OperationLog(SerializerMixin, db.Model):
    """IslemLog: yalnızca tetikleyiciler yazar, uygulama sadece okur."""

    __tablename__ = "operation_logs"

    operation_log_id = db.Column(BigId, primary_key=True)
    actor_user_id = db.Column(BigId, db.ForeignKey("users.user_id"))
    entity_name = db.Column(db.String(64), nullable=False)
    entity_id = db.Column(BigId, nullable=False)
    action_name = db.Column(db.String(32), nullable=False)
    details = db.Column(db.JSON)
    created_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())
