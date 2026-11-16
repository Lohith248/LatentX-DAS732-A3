"""Smoke test: both app pages run without exceptions, also after each control changes once.

Needs the committed W1 outputs (run the W1 build first). Run: python -m unittest discover -s tests -v
"""
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app"
TIMEOUT = 120


class AppTests(unittest.TestCase):
    def run_page(self, at: AppTest) -> AppTest:
        at.run(timeout=TIMEOUT)
        self.assertFalse(at.exception, [e.message for e in at.exception])
        return at

    def test_home(self):
        at = self.run_page(AppTest.from_file(str(APP / "Home.py")))
        self.assertTrue(at.title)

    def test_when_page_and_controls(self):
        at = self.run_page(AppTest.from_file(str(APP / "pages" / "1_When.py")))
        changes = [("selectbox", "iter1_family", "Identity theft & fraud"),
                   ("radio", "reliable_days", 30),
                   ("radio", "method", "drop"),
                   ("selectbox", "live_family", "Sex offences")]
        for kind, key, value in changes:
            getattr(at, kind)(key=key).set_value(value)
            self.run_page(at)


if __name__ == "__main__":
    unittest.main()
