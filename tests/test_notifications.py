"""Rezervasyon onay e-postası.

Flask-Mail test modunda e-posta göndermez; gönderilecek iletiler
mail.record_messages() ile yakalanıp içerikleri kontrol edilir.
"""

import unittest
from datetime import date
from unittest.mock import patch

from helpers import ApiTestCase

from app.entities import Reservation, SeasonalPrice
from app.extensions import db, mail


class NotificationTestCase(ApiTestCase):
    def seed(self):
        super().seed()
        db.session.add(
            Reservation(
                reservation_id=1,
                guest_id=1,
                room_id=7,
                check_in_date=date(2027, 3, 1),
                check_out_date=date(2027, 3, 4),
                guest_count=2,
                special_requests="Geç giriş",
                status="pending",
            )
        )
        db.session.add(
            SeasonalPrice(
                room_type_id=1,
                season_name="Bahar",
                valid_from=date(2027, 1, 1),
                valid_to=date(2027, 6, 1),
                nightly_rate=1000,
            )
        )
        db.session.commit()


class ConfirmationEmailTests(NotificationTestCase):
    extra_config = {"MAIL_SERVER": "smtp.test.local", "MAIL_DEFAULT_SENDER": "otel@test.local"}

    def test_sends_email_to_guest_when_reservation_is_confirmed(self):
        with mail.record_messages() as outbox:
            response = self.client.post(
                "/api/reservations/1/confirm", headers=self.reception_headers
            )

        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertEqual(body["status"], "confirmed")
        self.assertEqual(body["notification"], {"sent": True, "mode": "smtp", "to": "ayse@example.com"})

        self.assertEqual(len(outbox), 1)
        message = outbox[0]
        self.assertEqual(message.recipients, ["ayse@example.com"])
        self.assertIn("onaylandı", message.subject)
        self.assertIn("107", message.body)
        self.assertIn("01.03.2027", message.body)
        self.assertIn("3 gece", message.body)
        self.assertIn("Kişi sayısı    : 2", message.body)
        self.assertIn("3.000,00 TL", message.body)
        self.assertIn("Geç giriş", message.html)
        self.assertIn("/rezervasyonlarim", message.body)

    def test_smtp_failure_does_not_undo_confirmation(self):
        with patch.object(mail, "send", side_effect=OSError("SMTP down")):
            response = self.client.post(
                "/api/reservations/1/confirm", headers=self.reception_headers
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["notification"]["mode"], "error")
        with self.app.app_context():
            self.assertEqual(db.session.get(Reservation, 1).status, "confirmed")

    def test_no_email_when_confirmation_is_rejected(self):
        self.client.post("/api/reservations/1/confirm", headers=self.reception_headers)
        with mail.record_messages() as outbox:
            response = self.client.post(
                "/api/reservations/1/confirm", headers=self.reception_headers
            )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(outbox, [])


class EmailNotConfiguredTests(NotificationTestCase):
    def test_logs_email_instead_of_sending(self):
        with mail.record_messages() as outbox, self.assertLogs(self.app.logger, "WARNING") as logs:
            response = self.client.post(
                "/api/reservations/1/confirm", headers=self.reception_headers
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["notification"]["mode"], "log")
        self.assertEqual(outbox, [])
        self.assertIn("ayse@example.com", "\n".join(logs.output))


if __name__ == "__main__":
    unittest.main()
