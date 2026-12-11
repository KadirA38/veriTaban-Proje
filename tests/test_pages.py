"""Arayüz sayfaları: şablonların açıldığını ve gerekli dosyaların sunulduğunu kontrol eder.

Sayfalardaki veriler tarayıcıda JavaScript ile API'den alındığı için burada
yalnızca HTML iskeleti ve statik dosyalar test edilir.
"""

import unittest

from helpers import ApiTestCase


class PageTests(ApiTestCase):
    def assert_page(self, path, marker):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, path)
        self.assertIn("text/html", response.content_type)
        html = response.get_data(as_text=True)
        self.assertIn(marker, html)
        self.assertIn("/static/js/api.js", html)
        return html

    def test_search_page(self):
        self.assert_page("/", 'id="search-form"')

    def test_login_page(self):
        html = self.assert_page("/giris", 'id="login-form"')
        self.assertIn("/static/js/pages/auth.js", html)

    def test_register_page(self):
        self.assert_page("/kayit", 'id="register-form"')

    def test_my_reservations_page_requires_guest_role_in_browser(self):
        html = self.assert_page("/rezervasyonlarim", 'id="upcoming"')
        self.assertIn('data-required-roles="guest"', html)

    def test_reception_pages_require_staff_roles_in_browser(self):
        for path, marker in (
            ("/resepsiyon", 'id="arrivals"'),
            ("/resepsiyon/konaklama/5", 'data-stay-id="5"'),
            ("/resepsiyon/odalar", 'id="key-board"'),
            ("/resepsiyon/rezervasyon", 'id="reservation-form"'),
        ):
            html = self.assert_page(path, marker)
            self.assertIn('data-required-roles="receptionist admin"', html)
            self.assertIn("/static/css/staff.css", html)

    def test_admin_pages_require_admin_role_in_browser(self):
        for path, marker in (
            ("/yonetim", 'id="editor-form"'),
            ("/yonetim/raporlar", 'id="revenue-chart"'),
        ):
            html = self.assert_page(path, marker)
            self.assertIn('data-required-roles="admin"', html)

    def test_unknown_stay_page_id_is_404(self):
        response = self.client.get("/resepsiyon/konaklama/abc")
        self.assertEqual(response.status_code, 404)

    def test_static_files_are_served(self):
        for path in (
            "/static/css/app.css",
            "/static/css/staff.css",
            "/static/js/api.js",
            "/static/js/layout.js",
            "/static/js/checkout.js",
            "/static/js/bar_chart.js",
            "/static/js/pages/search.js",
            "/static/js/pages/my_reservations.js",
            "/static/js/pages/reception_today.js",
            "/static/js/pages/reception_stay.js",
            "/static/js/pages/reception_rooms.js",
            "/static/js/pages/reception_new_reservation.js",
            "/static/js/pages/admin_manage.js",
            "/static/js/pages/admin_reports.js",
        ):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, path)
            response.close()

    def test_api_paths_still_return_json_404(self):
        response = self.client.get("/api/missing")
        self.assertEqual(response.status_code, 404)
        self.assertIn("error", response.get_json())


if __name__ == "__main__":
    unittest.main()
