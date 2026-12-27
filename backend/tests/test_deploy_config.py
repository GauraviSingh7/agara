"""What fly.toml must say for the public address, and that the deploy guide agrees with it.

The 27 Dec plan: Fly and Supabase both in Singapore, as Fly has no region in India any more.
"""

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FLY = tomllib.loads((ROOT / "fly.toml").read_text(encoding="utf-8"))
GUIDE = (ROOT / "docs" / "deploy.md").read_text(encoding="utf-8")


def test_the_app_runs_in_singapore():
    assert FLY["primary_region"] == "sin"


def test_the_guide_puts_both_halves_in_singapore():
    assert "`sin`" in GUIDE
    assert "ap-southeast-1" in GUIDE
    assert "Mumbai" not in GUIDE and "ap-south-1" not in GUIDE


def test_the_guide_says_to_publish_the_google_app():
    # So a phone can sign in with an account nobody listed as a test user.
    assert "Publish app" in GUIDE


def test_one_copy_that_never_sleeps_and_migrates_first():
    service = FLY["http_service"]
    assert service["auto_stop_machines"] == "off" and service["auto_start_machines"] is False
    assert FLY["deploy"]["release_command"] == "python -m app.db.migrate"
    assert FLY["env"]["APP_ENV"] == "production"
    assert FLY["env"]["PUBLIC_URL"].startswith("https://")


def test_the_address_is_the_apps_own():
    # Google's sign-in and calendar redirects were made for this address.
    assert FLY["env"]["PUBLIC_URL"] == f"https://{FLY['app']}.fly.dev"
