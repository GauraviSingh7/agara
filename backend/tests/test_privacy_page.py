"""The privacy page Google's consent screen links to: https://agara-demo.fly.dev/privacy.html.

It is a plain file in frontend/public, so it is served from the built app with no login.
Everything it promises must be true of the code today.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "frontend" / "public" / "privacy.html"


def text() -> str:
    return PAGE.read_text(encoding="utf-8")


def test_there_is_a_privacy_page():
    assert PAGE.is_file()
    assert "<title>Privacy · Agara</title>" in text()


def test_it_says_who_to_write_to():
    assert "mailto:vaishnaviandom@gmail.com" in text()
    # Questions about Sarvam itself go to Sarvam's own policy.
    assert "https://sarvam.ai/privacy-policy" in text()


def test_it_names_who_handles_the_data_and_where():
    page = text()
    for who in ("Sarvam", "Google", "Supabase", "Fly.io", "Singapore"):
        assert who in page


def test_it_promises_nothing_the_app_does_not_do():
    page = text()
    # The app reads event titles when you ask what you have planned (27 Dec plan, section 7).
    assert "only see busy" not in page.lower()
    assert "Nobody else sees your calendar" in page
    # Phone numbers are not encrypted yet; only memories and calendar sign-ins are.
    assert "phone numbers are encrypted" not in page.lower()
