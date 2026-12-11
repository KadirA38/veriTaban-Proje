"""Resepsiyon uç noktaları.

Tetikleyiciler ve stored procedure'ler SQLite'ta olmadığı için onlara bağlı adımlar
(sp_check_out, sp_calculate_stay_total, görünümler) mock ile taklit edilir.
Bu adımların gerçek davranışı MySQL üzerinde Postman koleksiyonuyla test edilir.
"""

import unittest
from datetime import date, datetime, timedelta
from decimal import Decimal
from unittest.mock import patch

from helpers import ApiTestCase

from app.entities import (
    CleaningRecord,
    ExtraService,
    Reservation,
    Room,
    Staff,
    Stay,
    StayService,
)
from app.extensions import db


TODAY = date.today()
VIEWS = "app.repositories.front_desk_repository.FrontDeskViewRepository"
STAYS = "app.repositories.stay_repository.StayRepository"


class FrontDeskTestCase(ApiTestCase):
    def seed(self):
        super().seed()
        db.session.add(Room(room_id=8, room_number="108", room_type_id=1, floor_number=1))
        db.session.add(
            Staff(
                staff_id=2,
                first_name="Hasan",
                last_name="Çelik",
                job_title="housekeeping",
                hired_at=date(2023, 1, 1),
            )
        )
        db.session.add_all(
            [
                # Bugün giriş yapacak, onaylı
                Reservation(
                    reservation_id=1,
                    guest_id=1,
                    room_id=7,
                    check_in_date=TODAY,
                    check_out_date=TODAY + timedelta(days=2),
                    status="confirmed",
                ),
                # Şu an otelde kalan misafir
                Reservation(
                    reservation_id=2,
                    guest_id=1,
                    room_id=8,
                    check_in_date=TODAY - timedelta(days=1),
                    check_out_date=TODAY + timedelta(days=1),
                    status="checked_in",
                ),
                # İleri tarihli, onaylı
                Reservation(
                    reservation_id=3,
                    guest_id=1,
                    room_id=7,
                    check_in_date=TODAY + timedelta(days=10),
                    check_out_date=TODAY + timedelta(days=12),
                    status="confirmed",
                ),
            ]
        )
        db.session.flush()
        db.session.add(
            Stay(
                stay_id=1,
                reservation_id=2,
                actual_check_in=datetime.combine(TODAY - timedelta(days=1), datetime.min.time())
                + timedelta(hours=15),
                status="active",
            )
        )
        db.session.add_all(
            [
                ExtraService(service_id=1, service_name="Kahvaltı", unit_price=250),
                ExtraService(
                    service_id=2, service_name="Kapanan Hizmet", unit_price=99, is_active=False
                ),
            ]
        )
        db.session.add(CleaningRecord(cleaning_record_id=1, room_id=8, status="pending"))
        db.session.commit()


class ViewTests(FrontDeskTestCase):
    def test_today_list_splits_arrivals_and_departures(self):
        rows = [
            {"reservation_id": 1, "room_number": "107", "schedule_type": "arrival"},
            {"reservation_id": 9, "room_number": "101", "schedule_type": "departure"},
        ]
        with patch(f"{VIEWS}.today_arrivals_departures", return_value=rows):
            response = self.client.get("/api/front-desk/today", headers=self.reception_headers)

        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertEqual([r["reservation_id"] for r in body["arrivals"]], [1])
        self.assertEqual([r["reservation_id"] for r in body["departures"]], [9])

    def test_room_status_view(self):
        rows = [{"room_number": "101", "room_status": "cleaning", "last_cleaned_at": None}]
        with patch(f"{VIEWS}.room_statuses", return_value=rows):
            response = self.client.get("/api/front-desk/rooms", headers=self.admin_headers)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["rooms"], rows)

    def test_guest_cannot_access_front_desk(self):
        response = self.client.get("/api/front-desk/today", headers=self.guest_headers)
        self.assertEqual(response.status_code, 403)


class CheckInTests(FrontDeskTestCase):
    def test_checks_in_confirmed_reservation_for_today(self):
        response = self.client.post(
            "/api/reservations/1/check-in", headers=self.reception_headers
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "checked_in")

    def test_rejects_check_in_before_start_date(self):
        response = self.client.post(
            "/api/reservations/3/check-in", headers=self.reception_headers
        )
        self.assertEqual(response.status_code, 409)

    def test_rejects_already_checked_in(self):
        response = self.client.post(
            "/api/reservations/2/check-in", headers=self.reception_headers
        )
        self.assertEqual(response.status_code, 409)

    def test_guest_cannot_check_in(self):
        response = self.client.post("/api/reservations/1/check-in", headers=self.guest_headers)
        self.assertEqual(response.status_code, 403)


class StayServiceTests(FrontDeskTestCase):
    def test_adds_service_with_price_snapshot(self):
        response = self.client.post(
            "/api/stays/1/services",
            json={"service_id": 1, "quantity": 2},
            headers=self.reception_headers,
        )

        self.assertEqual(response.status_code, 201)
        body = response.get_json()
        self.assertEqual(body["line_total"], 500.0)
        self.assertEqual(body["added_by_staff_id"], 1)

    def test_rejects_inactive_service(self):
        response = self.client.post(
            "/api/stays/1/services",
            json={"service_id": 2},
            headers=self.reception_headers,
        )
        self.assertEqual(response.status_code, 404)

    def test_rejects_invalid_quantity(self):
        response = self.client.post(
            "/api/stays/1/services",
            json={"service_id": 1, "quantity": 0},
            headers=self.reception_headers,
        )
        self.assertEqual(response.status_code, 400)

    def test_rejects_completed_stay(self):
        with self.app.app_context():
            db.session.get(Stay, 1).status = "completed"
            db.session.commit()

        response = self.client.post(
            "/api/stays/1/services",
            json={"service_id": 1},
            headers=self.reception_headers,
        )
        self.assertEqual(response.status_code, 409)

    def test_stay_detail_uses_procedure_total_for_active_stay(self):
        with self.app.app_context():
            db.session.add(StayService(stay_id=1, service_id=1, quantity=1, unit_price=250))
            db.session.commit()

        with patch(f"{STAYS}.calculate_total", return_value=Decimal("2250.00")) as total:
            response = self.client.get("/api/stays/1", headers=self.reception_headers)

        self.assertEqual(response.status_code, 200)
        stay = response.get_json()["stay"]
        self.assertEqual(stay["current_total"], 2250.0)
        self.assertEqual(stay["services"][0]["service_name"], "Kahvaltı")
        total.assert_called_once_with(1)


class CheckOutTests(FrontDeskTestCase):
    def test_calls_checkout_procedure_and_returns_total(self):
        with patch(f"{STAYS}.check_out", return_value=Decimal("2000.00")) as check_out:
            response = self.client.post(
                "/api/reservations/2/check-out",
                json={"payment_method": "card"},
                headers=self.reception_headers,
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["total_amount"], 2000.0)
        check_out.assert_called_once_with(2, "card")
        with self.app.app_context():
            self.assertEqual(db.session.get(Stay, 1).checked_out_by_staff_id, 1)

    def test_rejects_reservation_that_is_not_checked_in(self):
        response = self.client.post(
            "/api/reservations/1/check-out",
            json={"payment_method": "cash"},
            headers=self.reception_headers,
        )
        self.assertEqual(response.status_code, 409)

    def test_rejects_unknown_payment_method(self):
        response = self.client.post(
            "/api/reservations/2/check-out",
            json={"payment_method": "bitcoin"},
            headers=self.reception_headers,
        )
        self.assertEqual(response.status_code, 400)


class CleaningTests(FrontDeskTestCase):
    def test_lists_pending_cleaning(self):
        response = self.client.get(
            "/api/front-desk/cleaning",
            query_string={"status": "pending"},
            headers=self.reception_headers,
        )

        self.assertEqual(response.status_code, 200)
        records = response.get_json()["cleaning_records"]
        self.assertEqual(records[0]["room_number"], "108")

    def test_completes_cleaning_with_housekeeping_staff(self):
        response = self.client.post(
            "/api/front-desk/cleaning/1/complete",
            json={"staff_id": 2, "notes": "Tamam"},
            headers=self.reception_headers,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "completed")
        self.assertEqual(response.get_json()["staff_id"], 2)

    def test_rejects_non_housekeeping_staff(self):
        response = self.client.post(
            "/api/front-desk/cleaning/1/complete",
            json={"staff_id": 1},
            headers=self.reception_headers,
        )
        self.assertEqual(response.status_code, 400)


class GuestSearchTests(FrontDeskTestCase):
    def test_searches_by_name(self):
        response = self.client.get(
            "/api/guests", query_string={"search": "pol"}, headers=self.reception_headers
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["guests"][0]["email"], "ayse@example.com")


if __name__ == "__main__":
    unittest.main()
