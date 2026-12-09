import unittest
from unittest.mock import patch

from helpers import ApiTestCase

from app.entities import RoomType, Staff, User
from app.extensions import db


MONTHLY = "app.repositories.report_repository.ReportRepository.monthly_report"


class CrudTests(ApiTestCase):
    def test_lists_room_types(self):
        response = self.client.get("/api/admin/room-types", headers=self.admin_headers)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["room_types"][0]["type_name"], "Standart")

    def test_creates_updates_and_deletes_room_type(self):
        created = self.client.post(
            "/api/admin/room-types",
            json={"type_name": "Deluxe", "capacity": 2, "base_price": 1500},
            headers=self.admin_headers,
        )
        self.assertEqual(created.status_code, 201)
        room_type_id = created.get_json()["room_type_id"]

        updated = self.client.put(
            f"/api/admin/room-types/{room_type_id}",
            json={"base_price": "1750.50"},
            headers=self.admin_headers,
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.get_json()["base_price"], 1750.5)
        self.assertEqual(updated.get_json()["capacity"], 2)

        deleted = self.client.delete(
            f"/api/admin/room-types/{room_type_id}", headers=self.admin_headers
        )
        self.assertEqual(deleted.status_code, 204)
        with self.app.app_context():
            self.assertIsNone(db.session.get(RoomType, room_type_id))

    def test_creates_room_with_type_name_in_response(self):
        response = self.client.post(
            "/api/admin/rooms",
            json={"room_number": "301", "room_type_id": 1, "floor_number": 3},
            headers=self.admin_headers,
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()["type_name"], "Standart")
        self.assertEqual(response.get_json()["room_status"], "available")

    def test_rejects_duplicate_room_number(self):
        response = self.client.post(
            "/api/admin/rooms",
            json={"room_number": "107", "room_type_id": 1, "floor_number": 1},
            headers=self.admin_headers,
        )
        self.assertEqual(response.status_code, 409)

    def test_validates_required_and_unknown_fields(self):
        missing = self.client.post(
            "/api/admin/extra-services",
            json={"service_name": "Spa"},
            headers=self.admin_headers,
        )
        self.assertEqual(missing.status_code, 400)
        self.assertIn("unit_price", missing.get_json()["error"])

        unknown = self.client.post(
            "/api/admin/extra-services",
            json={"service_name": "Spa", "unit_price": 900, "color": "red"},
            headers=self.admin_headers,
        )
        self.assertEqual(unknown.status_code, 400)

    def test_rejects_negative_price(self):
        response = self.client.post(
            "/api/admin/extra-services",
            json={"service_name": "Spa", "unit_price": -5},
            headers=self.admin_headers,
        )
        self.assertEqual(response.status_code, 400)

    def test_creates_seasonal_price(self):
        response = self.client.post(
            "/api/admin/seasonal-prices",
            json={
                "room_type_id": 1,
                "season_name": "Bayram",
                "valid_from": "2027-03-19",
                "valid_to": "2027-03-23",
                "nightly_rate": 1800,
            },
            headers=self.admin_headers,
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()["valid_to"], "2027-03-23")

    def test_update_requires_at_least_one_field(self):
        response = self.client.put(
            "/api/admin/room-types/1", json={}, headers=self.admin_headers
        )
        self.assertEqual(response.status_code, 400)

    def test_missing_item_returns_404(self):
        response = self.client.get("/api/admin/staff/999", headers=self.admin_headers)
        self.assertEqual(response.status_code, 404)

    def test_receptionist_cannot_manage(self):
        response = self.client.get("/api/admin/rooms", headers=self.reception_headers)
        self.assertEqual(response.status_code, 403)


class StaffAccountTests(ApiTestCase):
    def create_staff(self, job_title):
        response = self.client.post(
            "/api/admin/staff",
            json={
                "first_name": "Zeynep",
                "last_name": "Koç",
                "job_title": job_title,
                "hired_at": "2026-01-15",
            },
            headers=self.admin_headers,
        )
        self.assertEqual(response.status_code, 201)
        return response.get_json()["staff_id"]

    def test_creates_receptionist_account_that_can_log_in(self):
        staff_id = self.create_staff("receptionist")

        response = self.client.post(
            f"/api/admin/staff/{staff_id}/account",
            json={"email": "zeynep@otel.com", "password": "Resepsiyon1!"},
            headers=self.admin_headers,
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()["user"]["role"], "receptionist")
        token = self.login("zeynep@otel.com", "Resepsiyon1!")
        self.assertTrue(token)
        with self.app.app_context():
            user = db.session.query(User).filter_by(email="zeynep@otel.com").one()
            self.assertEqual(db.session.get(Staff, staff_id).user_id, user.user_id)

    def test_housekeeping_staff_cannot_get_account(self):
        staff_id = self.create_staff("housekeeping")

        response = self.client.post(
            f"/api/admin/staff/{staff_id}/account",
            json={"email": "kat@otel.com", "password": "Sifre1234"},
            headers=self.admin_headers,
        )
        self.assertEqual(response.status_code, 400)

    def test_rejects_second_account_for_same_staff(self):
        response = self.client.post(
            "/api/admin/staff/1/account",
            json={"email": "yeni@otel.com", "password": "Sifre1234"},
            headers=self.admin_headers,
        )
        self.assertEqual(response.status_code, 409)


class ReportTests(ApiTestCase):
    def report(self, month):
        return {
            "report_year": 2026,
            "report_month": month,
            "occupied_room_nights": 10,
            "available_room_nights": 600,
            "occupancy_rate_percent": 1.67,
            "revenue": 1000.0,
        }

    def test_monthly_report_calls_procedure(self):
        with patch(MONTHLY, return_value=self.report(11)) as monthly:
            response = self.client.get(
                "/api/admin/reports/monthly",
                query_string={"year": "2026", "month": "11"},
                headers=self.admin_headers,
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["occupancy_rate_percent"], 1.67)
        monthly.assert_called_once_with(2026, 11)

    def test_yearly_report_has_twelve_months(self):
        with patch(MONTHLY, side_effect=lambda year, month: self.report(month)):
            response = self.client.get(
                "/api/admin/reports/yearly",
                query_string={"year": "2026"},
                headers=self.admin_headers,
            )

        body = response.get_json()
        self.assertEqual(len(body["months"]), 12)
        self.assertEqual(body["total_revenue"], 12000.0)

    def test_rejects_invalid_month(self):
        response = self.client.get(
            "/api/admin/reports/monthly",
            query_string={"year": "2026", "month": "13"},
            headers=self.admin_headers,
        )
        self.assertEqual(response.status_code, 400)

    def test_logs_endpoint(self):
        response = self.client.get(
            "/api/admin/logs", query_string={"entity": "payments"}, headers=self.admin_headers
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["logs"], [])

    def test_reports_are_admin_only(self):
        response = self.client.get("/api/admin/reports/monthly", headers=self.guest_headers)
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
