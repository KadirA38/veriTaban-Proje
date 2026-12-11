import unittest
from datetime import date
from unittest.mock import patch

from helpers import ApiTestCase

from app.entities import Guest, Reservation, SeasonalPrice
from app.extensions import db


FIND_AVAILABLE = "app.repositories.room_repository.RoomRepository.find_available"

AVAILABLE_ROOM = {
    "room_id": 7,
    "room_number": "107",
    "floor_number": 1,
    "room_status": "available",
    "room_type_id": 1,
    "type_name": "Standart",
    "capacity": 2,
}


class RoomAvailabilityTests(ApiTestCase):
    def test_returns_rooms_and_dates(self):
        with patch(FIND_AVAILABLE, return_value=[AVAILABLE_ROOM]) as find_available:
            response = self.client.get(
                "/api/rooms/availability",
                query_string={
                    "check_in_date": "2026-11-10",
                    "check_out_date": "2026-11-12",
                    "room_type_id": "1",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json(),
            {
                "check_in_date": "2026-11-10",
                "check_out_date": "2026-11-12",
                "rooms": [{**AVAILABLE_ROOM, "nights": 2, "total_price": None}],
            },
        )
        self.assertEqual(find_available.call_args.args[2], 1)

    def test_total_price_uses_each_nights_season(self):
        with self.app.app_context():
            db.session.add_all(
                [
                    SeasonalPrice(
                        room_type_id=1,
                        season_name="Normal",
                        valid_from=date(2026, 1, 1),
                        valid_to=date(2026, 12, 25),
                        nightly_rate=1000,
                    ),
                    SeasonalPrice(
                        room_type_id=1,
                        season_name="Yılbaşı",
                        valid_from=date(2026, 12, 25),
                        valid_to=date(2027, 1, 5),
                        nightly_rate=1300,
                    ),
                ]
            )
            db.session.commit()

        with patch(FIND_AVAILABLE, return_value=[AVAILABLE_ROOM]):
            response = self.client.get(
                "/api/rooms/availability",
                query_string={"check_in_date": "2026-12-23", "check_out_date": "2026-12-27"},
            )

        room = response.get_json()["rooms"][0]
        self.assertEqual(room["nights"], 4)
        # 2 gece normal (2 x 1000) + 2 gece yılbaşı (2 x 1300)
        self.assertEqual(room["total_price"], 4600.0)

    def test_total_price_is_empty_when_a_night_has_no_price(self):
        with self.app.app_context():
            db.session.add(
                SeasonalPrice(
                    room_type_id=1,
                    season_name="Kısa",
                    valid_from=date(2026, 11, 10),
                    valid_to=date(2026, 11, 11),
                    nightly_rate=1000,
                )
            )
            db.session.commit()

        with patch(FIND_AVAILABLE, return_value=[AVAILABLE_ROOM]):
            response = self.client.get(
                "/api/rooms/availability",
                query_string={"check_in_date": "2026-11-10", "check_out_date": "2026-11-12"},
            )

        self.assertIsNone(response.get_json()["rooms"][0]["total_price"])

    def test_guest_count_filters_out_small_rooms(self):
        rooms = [
            AVAILABLE_ROOM,
            {**AVAILABLE_ROOM, "room_id": 9, "room_number": "109", "capacity": 4},
        ]
        with patch(FIND_AVAILABLE, return_value=rooms):
            response = self.client.get(
                "/api/rooms/availability",
                query_string={
                    "check_in_date": "2026-11-10",
                    "check_out_date": "2026-11-12",
                    "guest_count": "3",
                },
            )

        self.assertEqual([room["room_id"] for room in response.get_json()["rooms"]], [9])

    def test_rejects_invalid_guest_count_in_search(self):
        response = self.client.get(
            "/api/rooms/availability",
            query_string={
                "check_in_date": "2026-11-10",
                "check_out_date": "2026-11-12",
                "guest_count": "0",
            },
        )
        self.assertEqual(response.status_code, 400)

    def test_rejects_too_long_search(self):
        response = self.client.get(
            "/api/rooms/availability",
            query_string={"check_in_date": "2026-01-01", "check_out_date": "2026-06-01"},
        )
        self.assertEqual(response.status_code, 400)

    def test_rejects_invalid_date_range(self):
        response = self.client.get(
            "/api/rooms/availability",
            query_string={"check_in_date": "2026-11-12", "check_out_date": "2026-11-10"},
        )
        self.assertEqual(response.status_code, 400)

    def test_rejects_invalid_room_type(self):
        response = self.client.get(
            "/api/rooms/availability",
            query_string={
                "check_in_date": "2026-11-10",
                "check_out_date": "2026-11-12",
                "room_type_id": "abc",
            },
        )
        self.assertEqual(response.status_code, 400)


class CreateReservationTests(ApiTestCase):
    def reservation_payload(self, **overrides):
        payload = {
            "room_id": 7,
            "check_in_date": "2026-11-10",
            "check_out_date": "2026-11-12",
            "guest": {
                "first_name": "Ada",
                "last_name": "Yilmaz",
                "email": "ada@example.com",
                "phone": "+90 555 000 00 00",
            },
            "special_requests": "Quiet room",
        }
        payload.update(overrides)
        return payload

    def test_creates_guest_and_pending_reservation(self):
        with patch(FIND_AVAILABLE, return_value=[AVAILABLE_ROOM]):
            response = self.client.post(
                "/api/reservations",
                json=self.reservation_payload(),
                headers=self.reception_headers,
            )

        self.assertEqual(response.status_code, 201)
        body = response.get_json()
        self.assertEqual(body["room_id"], 7)
        self.assertEqual(body["status"], "pending")
        with self.app.app_context():
            guest = db.session.get(Guest, body["guest_id"])
            self.assertEqual(guest.email, "ada@example.com")
            reservation = db.session.get(Reservation, body["reservation_id"])
            self.assertEqual(reservation.special_requests, "Quiet room")
            self.assertEqual(reservation.created_by_user_id, 2)

    def test_reuses_existing_guest_by_email(self):
        payload = self.reservation_payload(
            guest={"first_name": "Ayşe", "last_name": "Polat", "email": "ayse@example.com"}
        )
        with patch(FIND_AVAILABLE, return_value=[AVAILABLE_ROOM]):
            response = self.client.post(
                "/api/reservations", json=payload, headers=self.reception_headers
            )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()["guest_id"], 1)

    def test_rejects_unavailable_room_without_side_effects(self):
        with patch(FIND_AVAILABLE, return_value=[]):
            response = self.client.post(
                "/api/reservations",
                json=self.reservation_payload(),
                headers=self.reception_headers,
            )

        self.assertEqual(response.status_code, 409)
        with self.app.app_context():
            self.assertEqual(db.session.query(Guest).count(), 1)
            self.assertEqual(db.session.query(Reservation).count(), 0)

    def test_rejects_unknown_room(self):
        response = self.client.post(
            "/api/reservations",
            json=self.reservation_payload(room_id=999),
            headers=self.reception_headers,
        )
        self.assertEqual(response.status_code, 404)

    def test_rejects_both_guest_id_and_guest(self):
        response = self.client.post(
            "/api/reservations",
            json=self.reservation_payload(guest_id=1),
            headers=self.reception_headers,
        )
        self.assertEqual(response.status_code, 400)

    def test_requires_json_body(self):
        response = self.client.post(
            "/api/reservations", data="not json", headers=self.reception_headers
        )
        self.assertEqual(response.status_code, 400)

    def test_stores_guest_count(self):
        with patch(FIND_AVAILABLE, return_value=[AVAILABLE_ROOM]):
            response = self.client.post(
                "/api/reservations",
                json=self.reservation_payload(guest_count=2),
                headers=self.reception_headers,
            )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()["guest_count"], 2)

    def test_guest_count_defaults_to_one(self):
        with patch(FIND_AVAILABLE, return_value=[AVAILABLE_ROOM]):
            response = self.client.post(
                "/api/reservations",
                json=self.reservation_payload(),
                headers=self.reception_headers,
            )
        self.assertEqual(response.get_json()["guest_count"], 1)

    def test_rejects_guest_count_above_room_capacity(self):
        # Test odası Standart: kapasite 2
        response = self.client.post(
            "/api/reservations",
            json=self.reservation_payload(guest_count=3),
            headers=self.reception_headers,
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("capacity", response.get_json()["error"])
        with self.app.app_context():
            self.assertEqual(db.session.query(Reservation).count(), 0)

    def test_requires_authentication(self):
        response = self.client.post("/api/reservations", json=self.reservation_payload())
        self.assertEqual(response.status_code, 401)

    def test_guest_books_for_own_guest_record(self):
        payload = self.reservation_payload()
        del payload["guest"]
        with patch(FIND_AVAILABLE, return_value=[AVAILABLE_ROOM]):
            response = self.client.post(
                "/api/reservations", json=payload, headers=self.guest_headers
            )

        self.assertEqual(response.status_code, 201)
        body = response.get_json()
        self.assertEqual(body["guest_id"], 1)
        self.assertEqual(body["created_by_user_id"], 3)

    def test_guest_cannot_book_for_someone_else(self):
        payload = self.reservation_payload(guest_id=2)
        del payload["guest"]
        response = self.client.post(
            "/api/reservations", json=payload, headers=self.guest_headers
        )
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
