import unittest
from datetime import date

from helpers import ApiTestCase

from app.entities import ExtraService, Guest, Reservation
from app.extensions import db


class ReservationManagementTestCase(ApiTestCase):
    def seed(self):
        super().seed()
        db.session.add(Guest(first_name="Mehmet", last_name="Aslan", email="mehmet@example.com"))
        db.session.flush()
        db.session.add_all(
            [
                # Ayşe'nin (misafir 1) rezervasyonları
                Reservation(
                    reservation_id=1,
                    guest_id=1,
                    room_id=7,
                    check_in_date=date(2026, 1, 10),
                    check_out_date=date(2026, 1, 12),
                    status="completed",
                ),
                Reservation(
                    reservation_id=2,
                    guest_id=1,
                    room_id=7,
                    check_in_date=date(2027, 3, 1),
                    check_out_date=date(2027, 3, 4),
                    status="pending",
                ),
                # Mehmet'in (misafir 2) rezervasyonu
                Reservation(
                    reservation_id=3,
                    guest_id=2,
                    room_id=7,
                    check_in_date=date(2027, 4, 1),
                    check_out_date=date(2027, 4, 2),
                    status="confirmed",
                ),
            ]
        )
        db.session.add_all(
            [
                ExtraService(service_name="Kahvaltı", unit_price=250),
                ExtraService(service_name="Eski Hizmet", unit_price=10, is_active=False),
            ]
        )
        db.session.commit()


class MyReservationsTests(ReservationManagementTestCase):
    def test_guest_sees_only_own_reservations(self):
        response = self.client.get("/api/reservations/my", headers=self.guest_headers)

        self.assertEqual(response.status_code, 200)
        ids = [item["reservation_id"] for item in response.get_json()["reservations"]]
        self.assertEqual(sorted(ids), [1, 2])

    def test_filters_completed_history(self):
        response = self.client.get(
            "/api/reservations/my",
            query_string={"status": "completed"},
            headers=self.guest_headers,
        )

        reservations = response.get_json()["reservations"]
        self.assertEqual([item["reservation_id"] for item in reservations], [1])
        self.assertEqual(reservations[0]["room_number"], "107")
        self.assertEqual(reservations[0]["nights"], 2)

    def test_staff_cannot_use_guest_endpoint(self):
        response = self.client.get("/api/reservations/my", headers=self.reception_headers)
        self.assertEqual(response.status_code, 403)

    def test_guest_cannot_view_other_guests_reservation(self):
        response = self.client.get("/api/reservations/3", headers=self.guest_headers)
        self.assertEqual(response.status_code, 404)


class StaffReservationListTests(ReservationManagementTestCase):
    def test_lists_with_status_filter(self):
        response = self.client.get(
            "/api/reservations",
            query_string={"status": "confirmed"},
            headers=self.reception_headers,
        )

        self.assertEqual(response.status_code, 200)
        reservations = response.get_json()["reservations"]
        self.assertEqual([item["reservation_id"] for item in reservations], [3])
        self.assertEqual(reservations[0]["guest_name"], "Mehmet Aslan")

    def test_lists_reservations_overlapping_date_range(self):
        response = self.client.get(
            "/api/reservations",
            query_string={"date_from": "2027-03-03", "date_to": "2027-04-01"},
            headers=self.reception_headers,
        )
        ids = [item["reservation_id"] for item in response.get_json()["reservations"]]
        self.assertEqual(ids, [2])

    def test_guest_cannot_list_all_reservations(self):
        response = self.client.get("/api/reservations", headers=self.guest_headers)
        self.assertEqual(response.status_code, 403)

    def test_rejects_unknown_status(self):
        response = self.client.get(
            "/api/reservations",
            query_string={"status": "unknown"},
            headers=self.reception_headers,
        )
        self.assertEqual(response.status_code, 400)


class CancelAndConfirmTests(ReservationManagementTestCase):
    def test_guest_cancels_own_pending_reservation(self):
        response = self.client.post("/api/reservations/2/cancel", headers=self.guest_headers)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "cancelled")

    def test_guest_cannot_cancel_other_guests_reservation(self):
        response = self.client.post("/api/reservations/3/cancel", headers=self.guest_headers)

        self.assertEqual(response.status_code, 404)
        with self.app.app_context():
            self.assertEqual(db.session.get(Reservation, 3).status, "confirmed")

    def test_completed_reservation_cannot_be_cancelled(self):
        response = self.client.post("/api/reservations/1/cancel", headers=self.guest_headers)
        self.assertEqual(response.status_code, 409)

    def test_reception_confirms_pending_reservation(self):
        response = self.client.post(
            "/api/reservations/2/confirm", headers=self.reception_headers
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "confirmed")

    def test_only_pending_reservation_can_be_confirmed(self):
        response = self.client.post(
            "/api/reservations/3/confirm", headers=self.reception_headers
        )
        self.assertEqual(response.status_code, 409)

    def test_guest_cannot_confirm(self):
        response = self.client.post("/api/reservations/2/confirm", headers=self.guest_headers)
        self.assertEqual(response.status_code, 403)


class CatalogTests(ReservationManagementTestCase):
    def test_room_types_are_public(self):
        response = self.client.get("/api/room-types")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["room_types"][0]["type_name"], "Standart")

    def test_extra_services_list_only_active_for_staff(self):
        response = self.client.get("/api/extra-services", headers=self.reception_headers)

        self.assertEqual(response.status_code, 200)
        names = [item["service_name"] for item in response.get_json()["extra_services"]]
        self.assertEqual(names, ["Kahvaltı"])

    def test_extra_services_require_staff(self):
        response = self.client.get("/api/extra-services", headers=self.guest_headers)
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
