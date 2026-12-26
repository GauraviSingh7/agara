"""The links that ring someone. Starting a call from the chat: tests/chat/test_call_button.py."""

from app.features.calls import service
from app.features.calls.models import CallChannel


def test_build_phone_link_strips_formatting():
    link = service.build_link(CallChannel.phone, "+91 98 765 43210")
    assert link == "tel:+919876543210"


def test_build_whatsapp_link_includes_text():
    link = service.build_link(CallChannel.whatsapp, "+919876543210", "I'm free till 9")
    assert link.startswith("https://wa.me/919876543210?text=")
    assert "till" in link  # url-encoded intact
