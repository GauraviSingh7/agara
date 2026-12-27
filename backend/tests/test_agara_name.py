"""The app is called Agara everywhere a person can see it, not "AI Atlas"."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("name", ["frontend/chat.html", "frontend/record.html", "README.md"])
def test_pages_and_readme_say_agara(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    assert "AI Atlas" not in text
    assert "Agara" in text

