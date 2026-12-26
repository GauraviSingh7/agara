"""Tapping Call: the number comes from the person, and the chat asks afterwards."""

from datetime import UTC, datetime

import pytest

from app.core.rhythm import PersonRhythm, Rhythm
from app.features.calls.api import router as calls_router
from app.features.nudges.models import NudgeState
from app.features.nudges.queries import store as nudge_store
from app.features.nudges.service import create_nudge

from ..conftest import DADI, OM
from .conftest import NANA, OM_FRIEND, cards


@pytest.fixture(autouse=True)
def with_calls(app):
    app.include_router(calls_router)


def talked(client) -> list[dict]:
    return [card for card in cards(client) if card["kind"] == "talked"]


def test_the_number_is_the_persons_own_and_the_chat_asks_after(om):
    r = om.post("/v1/calls", json={"person_id": str(NANA.id)})

    assert r.status_code == 200, r.text
    assert r.json()["link"] == "tel:+919876543210"
    [card] = talked(om)
    assert (card["nickname"], card["answer"]) == ("Nana", None)


def test_nobody_outside_your_circle(om):
    r = om.post("/v1/calls", json={"person_id": str(OM_FRIEND.id)})  # in Riya's circle

    assert r.status_code == 404
    assert talked(om) == []


def test_someone_with_no_number_says_so(om):
    r = om.post("/v1/calls", json={"person_id": str(DADI.id)})

    assert r.status_code == 422
    assert "number" in r.json()["detail"]
    assert talked(om) == []


async def test_a_call_from_a_nudge_marks_it_acted_on(om):
    nana = PersonRhythm(person_id=NANA.id, name="Nana", rhythm=Rhythm.weekly)
    nudge = await create_nudge(OM, nana, "a good moment to call", datetime.now(UTC))

    r = om.post("/v1/calls", json={"person_id": str(NANA.id), "nudge_id": str(nudge.id)})

    assert r.status_code == 200, r.text
    assert (await nudge_store().get(nudge.id)).state == NudgeState.acted
