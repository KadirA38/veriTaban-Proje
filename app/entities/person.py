from app.entities.base import BigId, SerializerMixin
from app.extensions import db


USER_ROLES = ("guest", "receptionist", "admin")
STAFF_JOB_TITLES = ("receptionist", "housekeeping", "manager")


class Guest(SerializerMixin, db.Model):
    """Misafir."""

    __tablename__ = "guests"

    guest_id = db.Column(BigId, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    identity_number = db.Column(db.String(20), unique=True)
    email = db.Column(db.String(254), nullable=False, unique=True)
    phone = db.Column(db.String(32))
    date_of_birth = db.Column(db.Date)
    created_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())


class User(SerializerMixin, db.Model):
    """Kullanici: giriş bilgileri ve rol. Misafir ya da personel kaydına bağlanır."""

    __tablename__ = "users"
    hidden_fields = frozenset({"password_hash"})

    user_id = db.Column(BigId, primary_key=True)
    guest_id = db.Column(BigId, db.ForeignKey("guests.guest_id"), unique=True)
    email = db.Column(db.String(254), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(
        db.Enum(*USER_ROLES, name="user_role"), nullable=False, default="guest"
    )
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())

    guest = db.relationship("Guest")
    staff = db.relationship("Staff", back_populates="user", uselist=False)


class Staff(SerializerMixin, db.Model):
    """Personel: resepsiyon, kat görevlisi veya yönetici."""

    __tablename__ = "staff"

    staff_id = db.Column(BigId, primary_key=True)
    user_id = db.Column(BigId, db.ForeignKey("users.user_id"), unique=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    job_title = db.Column(
        db.Enum(*STAFF_JOB_TITLES, name="staff_job_title"), nullable=False
    )
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    hired_at = db.Column(db.Date, nullable=False)

    user = db.relationship("User", back_populates="staff")
