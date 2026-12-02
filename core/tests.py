"""Regression tests for issue #7: light mode flashing dark on a refresh.

The stored theme lived only in localStorage, so the served markup never said
which mode to paint in — every page started dark and repainted once the inline
script read localStorage, flashing dark on every navigation/refresh.
"""
import re

from django.test import TestCase, override_settings
from django.urls import reverse

BASE_HTML = (
    '<!DOCTYPE html>\n<html lang="en">\n<head>\n'
    '<meta name="theme-color" content="#1c1c21">\n'
    '<script>\n(function() {\n'
    "    var saved = localStorage.getItem('theme') || 'dark';\n"
    "    document.documentElement.setAttribute('data-theme', saved);\n"
    "})();\n</script>\n</head>\n<body></body>\n</html>\n"
)

DATA_THEME = re.compile(r'<html[^>]*\bdata-theme="([^"]*)"')
THEME_COLOR = re.compile(r'<meta name="theme-color" content="([^"]*)"')


def theme_in(html):
    match = DATA_THEME.search(html)
    return match.group(1) if match else None


def theme_color_in(html):
    match = THEME_COLOR.search(html)
    return match.group(1) if match else None


@override_settings(ALLOWED_HOSTS=["testserver"])
class RenderedThemeTests(TestCase):
    """A page must paint in the saved theme before any script runs."""

    def setUp(self):
        self.client.cookies["theme"] = "light"

    def _html(self, url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, url)
        return response.content.decode()

    def test_light_mode_is_in_the_first_markup_of_a_refreshed_page(self):
        # The issue's repro: light mode selected, then a page that requires a
        # refresh. data-theme must already be light on the start tag itself —
        # the browser paints from it as the markup streams, before any script.
        html = self._html(reverse("home"))
        match = DATA_THEME.search(html)
        self.assertIsNotNone(match, "no data-theme rendered on <html>")
        self.assertEqual(match.group(1), "light")
        self.assertLess(match.start(), html.index("<head>"),
                        "data-theme belongs on the <html> start tag")

    def test_baseline_markup_marks_nothing_light_before_the_script(self):
        # origin/main: nothing light in the pre-script markup, so the browser
        # has no choice but to paint dark first and flip after.
        match = DATA_THEME.search(BASE_HTML)
        self.assertIsNone(match)
        self.assertEqual(theme_color_in(BASE_HTML), "#1c1c21")

    def test_saved_light_mode_survives_each_kind_of_refresh(self):
        # Public page, and the pages a refresh reaches through a redirect.
        self.assertEqual(theme_in(self._html(reverse("home"))), "light")
        for url in ("login", "register"):
            with self.subTest(url=url):
                response = self.client.get(reverse(url), follow=True)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(theme_in(response.content.decode()), "light")

    def test_no_cookie_keeps_the_dark_default(self):
        del self.client.cookies["theme"]
        html = self._html(reverse("home"))
        self.assertEqual(theme_in(html), "dark")
        self.assertEqual(theme_color_in(html), "#1c1c21")

    def test_theme_color_meta_matches_the_rendered_mode(self):
        # Baseline: the meta is hardcoded dark even for a light-mode user.
        self.assertEqual(theme_color_in(BASE_HTML), "#1c1c21")
        self.assertEqual(theme_color_in(self._html(reverse("home"))), "#f4f3f1")
        self.client.cookies["theme"] = "dark"
        self.assertEqual(theme_color_in(self._html(reverse("home"))), "#1c1c21")

    def test_cookie_is_written_by_the_bootstrap_that_applies_the_saved_mode(self):
        html = self._html(reverse("home"))
        # localStorage still wins for a tab whose cookie was lost: the bootstrap
        # that applies it hands the mode back to the server, so the next
        # refresh is already marked light and never paints dark.
        start = html.rindex("(function()", 0, html.index("updateThemeIcon(saved)"))
        bootstrap = html[start:html.index("</script>", start)]
        self.assertIn("setThemeCookie", bootstrap,
                      "the load-time bootstrap does not persist the mode")
