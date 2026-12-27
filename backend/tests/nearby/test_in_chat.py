"""A match in the real app: both are told once, in their chat, and the reply says it too."""

from datetime import timedelta

import h3
import pytest

from app.features.moments.models import now

from ..privacy.test_other_users import OM, RIYA, running

OMS_RIYA = "00000000-0000-4000-8000-000000000013"
RIYAS_OM = "00000000-0000-4000-8000-000000000021"
HERE = h3.latlng_to_cell(12.9716, 77.5946, 7)


@pytest.fixture(params=["memory", "postgres"])
def client(request, tmp_path):
    url = request.getfixturevalue("database_url") if request.param == "postgres" else None
    with running(tmp_path, url) as client:
        yield client


def call(client, method, user, path, **body):
    headers = {"X-Demo-User": str(user)}
    return client.request(method, path, json=body or None, headers=headers)


def press(client, user, person):
    until = (now() + timedelta(hours=1)).isoformat()
    return call(client, "POST", user, f"/v1/nearby/{person}/press", cell=HERE, until=until)


def nearby_cards(client, user) -> list[dict]:
    messages = call(client, "GET", user, "/v1/chat/messages").json()
    return [m["card"] for m in messages if m["card"] and m["card"]["kind"] == "nearby"]


def test_both_are_told_once_and_alike(client):
    for user, person in ((OM, OMS_RIYA), (RIYA, RIYAS_OM)):
        assert call(client, "PUT", user, f"/v1/nearby/{person}", adult=True).status_code == 200

    first = press(client, OM, OMS_RIYA).json()
    assert first["matched"] is False
    assert nearby_cards(client, OM) == nearby_cards(client, RIYA) == []

    second = press(client, RIYA, RIYAS_OM).json()
    assert second["matched"] is True
    assert nearby_cards(client, OM) == [
        {"kind": "nearby", "nickname": "Riya", "person_id": OMS_RIYA}
    ]
    assert nearby_cards(client, RIYA) == [
        {"kind": "nearby", "nickname": "Om", "person_id": RIYAS_OM}
    ]
    # Another tap is the ordinary answer, and no second card.
    assert press(client, RIYA, RIYAS_OM).json()["matched"] is False
    assert len(nearby_cards(client, OM)) == len(nearby_cards(client, RIYA)) == 1
