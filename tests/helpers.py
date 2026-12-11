"""Test yardımcıları.

Her testte şu kullanıcılar hazırdır (şifre: Sifre123!):
    admin@test.com (admin), resepsiyon@test.com (receptionist, personel 1),
    ayse@example.com (guest, misafir 1)

Testler MySQL gerektirmez: SQLite bellek veritabanında entity'lerden tablolar
oluşturulur. MySQL'e özgü stored procedure çağrıları unittest.mock ile taklit edilir.
"""

import logging
import unittest
from datetime import date

from werkzeug.security import generate_password_hash

from app import create_app
from app.entities import Guest, Room, RoomType, Staff, User
from app.extensions import db


TEST_CONFIG = {
    "TESTING": True,
    "SECRET_KEY": "test-only-secret-key-with-at-least-32-chars",
    "JWT_SECRET_KEY": "test-only-jwt-key-with-at-least-32-characters",
    "SQLALCHEMY_DATABASE_URI": "sqlite://",
    # .env'de e-posta ayarı olsa bile testler gerçek e-posta göndermez.
    "MAIL_SERVER": None,
    "MAIL_SUPPRESS_SEND": True,
}


TEST_PASSWORD = "Sifre123!"


class ApiTestCase(unittest.TestCase):
    # Alt sınıflar test ayarlarını genişletebilir (ör. e-posta sunucusu).
    extra_config = {}

    def setUp(self):
        self.app = create_app({**TEST_CONFIG, **self.extra_config})
        # Beklenen uyarılar (ör. loga yazılan e-posta) test çıktısını kirletmesin.
        self.app.logger.setLevel(logging.ERROR)
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()
            self.seed()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()

    def seed(self):
        """Her testten önce eklenen asgari veri."""
        room_type = RoomType(type_name="Standart", capacity=2, base_price=1000)
        db.session.add(room_type)
        db.session.flush()
        db.session.add(
            Room(
                room_id=7,
                room_number="107",
                room_type_id=room_type.room_type_id,
                floor_number=1,
            )
        )
        db.session.add(
            Guest(
                first_name="Ayşe",
                last_name="Polat",
                email="ayse@example.com",
                date_of_birth=date(1999, 1, 1),
            )
        )
        db.session.flush()

        # Testleri hızlandırmak için düşük maliyetli hash kullanılır.
        password_hash = generate_password_hash(TEST_PASSWORD, method="pbkdf2:sha256:1000")
        db.session.add_all(
            [
                User(user_id=1, email="admin@test.com", password_hash=password_hash, role="admin"),
                User(
                    user_id=2,
                    email="resepsiyon@test.com",
                    password_hash=password_hash,
                    role="receptionist",
                ),
                User(
                    user_id=3,
                    guest_id=1,
                    email="ayse@example.com",
                    password_hash=password_hash,
                    role="guest",
                ),
            ]
        )
        db.session.flush()
        db.session.add(
            Staff(
                staff_id=1,
                user_id=2,
                first_name="Ali",
                last_name="Yılmaz",
                job_title="receptionist",
                hired_at=date(2024, 1, 1),
            )
        )
        db.session.commit()

    def login(self, email, password=None):
        response = self.client.post(
            "/api/auth/login",
            json={"email": email, "password": password or TEST_PASSWORD},
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        return response.get_json()["access_token"]

    def auth_header(self, email):
        return {"Authorization": f"Bearer {self.login(email)}"}

    @property
    def admin_headers(self):
        return self.auth_header("admin@test.com")

    @property
    def reception_headers(self):
        return self.auth_header("resepsiyon@test.com")

    @property
    def guest_headers(self):
        return self.auth_header("ayse@example.com")
