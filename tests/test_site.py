"""Automatisierte Anonymitäts- und Funktionsprüfungen für die ARTEMIS-Landingpage."""

import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMAIN = "artermis-project.net"
OWUI_URL = f"https://ki.{DOMAIN}"

FORBIDDEN_TERMS = [
    "dissertation",
    "promotion",
    "doktor",
    "studie",
    "studien",
    "chest pain",
    "cpu",
    "nora",
    "medizin",
    "klinik",
    "krankenhaus",
    "universit",
    "akronym",
    "artemis ist",
    "steht für",
]

SENSITIVE_FILES = [
    ".env",
    ".env.",
    ".git-credentials",
    "id_rsa",
    "id_ed25519",
]


def read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read()


class TestSite(unittest.TestCase):
    def test_title(self):
        html = read("index.html")
        self.assertIn("<title>ARTEMIS Project</title>", html)

    def test_h1(self):
        html = read("index.html")
        self.assertIn("<h1", html)
        self.assertEqual(1, html.count("<h1"))
        self.assertRegex(html, r"<h1[^>]*>\s*ARTEMIS Project\s*</h1>")

    def test_no_forbidden_terms(self):
        for name in ("index.html", "styles.css", "README.md"):
            content = read(name).lower()
            for term in FORBIDDEN_TERMS:
                self.assertNotIn(term, content, f"Verbotener Begriff '{term}' in {name}")

    def test_link_target(self):
        html = read("index.html")
        self.assertIn(f'href="{OWUI_URL}"', html)
        self.assertIn('rel="noopener noreferrer"', html)

    def test_no_forms_or_tracking(self):
        html = read("index.html")
        for tag in ("<form", "<script", "<iframe", "<embed", "<object"):
            self.assertNotIn(tag, html)
        for term in ("google", "gtag", "analytics", "matomo", "plausible", "facebook", "twitter"):
            self.assertNotIn(term, html.lower())

    def test_no_external_resources(self):
        html = read("index.html")
        # Alle Ressourcen-URLs (src) müssen lokal sein; der einzige externe
        # href ist der geprüfte Link zum geschützten Bereich.
        for match in re.findall(r'src="([^"]+)"', html):
            self.assertFalse(match.startswith("http"), f"Externe Ressource: {match}")
        for match in re.findall(r'href="([^"]+)"', html):
            if match == OWUI_URL:
                continue
            self.assertFalse(match.startswith("http"), f"Externe Ressource: {match}")

    def test_no_insecure_http(self):
        for name in ("index.html", "styles.css"):
            self.assertNotIn("http://", read(name))

    def test_no_external_webfonts(self):
        css = read("styles.css")
        self.assertNotIn("@import", css)
        self.assertNotIn("url(", css)
        self.assertNotIn("fonts.googleapis", css)

    def test_cname(self):
        self.assertEqual(DOMAIN, read("CNAME").strip())

    def test_no_sensitive_files(self):
        for root, dirs, files in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d != ".git"]
            for name in files:
                low = name.lower()
                for pattern in SENSITIVE_FILES:
                    self.assertNotIn(pattern, low, f"Sensible Datei im Repo: {name}")
                self.assertNotIn(".pdf", low)
                self.assertNotIn(".docx", low)
                self.assertNotIn(".xlsx", low)
                self.assertNotIn(".csv", low)

    def test_no_internal_markdown(self):
        for root, dirs, files in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d != ".git"]
            for name in files:
                if name.endswith(".md"):
                    self.assertEqual("README.md", name, f"Interne Markdown-Datei: {name}")

    def test_svg_clean(self):
        svg = read("favicon.svg")
        self.assertNotIn("creator", svg)
        self.assertNotIn("author", svg)
        self.assertNotIn("<!--", svg)

    def test_html_no_comments(self):
        self.assertNotIn("<!--", read("index.html"))

    def test_keyboard_focus(self):
        css = read("styles.css")
        self.assertIn(":focus-visible", css)


if __name__ == "__main__":
    unittest.main()
