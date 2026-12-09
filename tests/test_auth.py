import unittest

from flask import Blueprint
from helpers import ApiTestCase

from app.entities import Guest, User
from app.extensions import db
from app.utils.security import roles_required


class RegisterTests(ApiTestCase):
    def register(self, **overrides):
        payload = {
            "first_name": "Can",
            "last_name": "Demir",
            "email": "can@example.com",
            "password": "GucluSifre1",
            "phone": "+90 555 111 22 33",
            "identity_number": "12345678901",
            "date_of_birth": "2001-05-04",
        }
        payload.update(overrides)
        return self.client.post("/api/auth/register", json=payload)

    def test_creates_guest_account_and_returns_token(self):
        response = self.register()

        self.assertEqual(response.status_code, 201)
        body = response.get_json()
        self.assertTrue(body["access_token"])
        self.assertEqual(body["user"]["role"], "guest")
        self.assertEqual(body["user"]["guest"]["identity_number"], "12345678901")
        self.assertNotIn("password_hash", body["user"])

    def test_stores_hashed_password(self):
        self.register()
        with self.app.app_context():
            user = db.session.query(User).filter_by(email="can@example.com").one()
            self.assertNotEqual(user.password_hash, "GucluSifre1")

    def test_links_existing_guest_record_with_same_email(self):
        with self.app.app_context():
            db.session.add(Guest(first_name="Can", last_name="Demir", email="can@example.com"))
            db.session.commit()

        response = self.register()

        self.assertEqual(response.status_code, 201)
        with self.app.app_context():
            self.assertEqual(
                db.session.query(Guest).filter_by(email="can@example.com").count(), 1
            )

    def test_rejects_duplicate_email(self):
        response = self.register(email="admin@test.com")
        self.assertEqual(response.status_code, 409)

    def test_rejects_short_password(self):
        response = self.register(password="kisa")
        self.assertEqual(response.status_code, 400)


class LoginTests(ApiTestCase):
    def test_returns_token_with_role(self):
        response = self.client.post(
            "/api/auth/login",
            json={"email": "resepsiyon@test.com", "password": "Sifre123!"},
        )

        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertEqual(body["token_type"], "Bearer")
        self.assertEqual(body["user"]["role"], "receptionist")
        self.assertEqual(body["user"]["staff"]["staff_id"], 1)

    def test_rejects_wrong_password(self):
        response = self.client.post(
            "/api/auth/login",
            json={"email": "admin@test.com", "password": "yanlis-sifre"},
        )
        self.assertEqual(response.status_code, 401)

    def test_rejects_disabled_account(self):
        with self.app.app_context():
            db.session.get(User, 1).is_active = False
            db.session.commit()

        response = self.client.post(
            "/api/auth/login",
            json={"email": "admin@test.com", "password": "Sifre123!"},
        )
        self.assertEqual(response.status_code, 403)

    def test_me_returns_profile(self):
        response = self.client.get("/api/auth/me", headers=self.guest_headers)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["guest"]["guest_id"], 1)

    def test_me_requires_token(self):
        response = self.client.get("/api/auth/me")
        self.assertEqual(response.status_code, 401)

    def test_rejects_invalid_token(self):
        response = self.client.get(
            "/api/auth/me", headers={"Authorization": "Bearer not-a-token"}
        )
        self.assertEqual(response.status_code, 401)


class RoleTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        # Rol kontrolünü uygulamadan bağımsız denemek için geçici bir uç nokta.
        blueprint = Blueprint("role_test", __name__)

        @blueprint.get("/api/test/admin-only")
        @roles_required("admin")
        def admin_only():
            return {"ok": True}

        self.app.register_blueprint(blueprint)

    def test_allows_matching_role(self):
        response = self.client.get("/api/test/admin-only", headers=self.admin_headers)
        self.assertEqual(response.status_code, 200)

    def test_forbids_other_roles(self):
        for headers in (self.reception_headers, self.guest_headers):
            response = self.client.get("/api/test/admin-only", headers=headers)
            self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
