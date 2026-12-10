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

    def test_static_files_are_served(self):
        for path in (
            "/static/css/app.css",
            "/static/js/api.js",
            "/static/js/layout.js",
            "/static/js/pages/search.js",
            "/static/js/pages/my_reservations.js",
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
