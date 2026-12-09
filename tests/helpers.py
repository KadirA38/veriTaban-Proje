"""Test yardımcıları.

Testler MySQL gerektirmez: SQLite bellek veritabanında entity'lerden tablolar
oluşturulur. MySQL'e özgü stored procedure çağrıları unittest.mock ile taklit edilir.
"""

import unittest
from datetime import date

from app import create_app
from app.entities import Guest, Room, RoomType
from app.extensions import db


TEST_CONFIG = {
    "TESTING": True,
    "SECRET_KEY": "test-only-secret",
    "SQLALCHEMY_DATABASE_URI": "sqlite://",
}


class ApiTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TEST_CONFIG)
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
        db.session.commit()
