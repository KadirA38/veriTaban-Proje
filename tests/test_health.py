import unittest

from helpers import ApiTestCase


class HealthCheckTests(ApiTestCase):
    def test_health_check_reports_connected_database(self):
        response = self.client.get("/api/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json(),
            {"status": "ok", "database": "connected"},
        )

    def test_unknown_endpoint_returns_json_404(self):
        response = self.client.get("/api/does-not-exist")

        self.assertEqual(response.status_code, 404)
        self.assertIn("error", response.get_json())


if __name__ == "__main__":
    unittest.main()
