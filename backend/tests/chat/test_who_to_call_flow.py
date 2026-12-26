""""Yes" to "Did you two talk?" tells the agent who to suggest next."""

from datetime import UTC, datetime, timedelta

import pytest

from app.features.calls.api import router as calls_router
from app.features.calls.talks import store as talks
from app.scheduler.nudge_job import nudge_into_chat

from ..conftest import DADI, OM
from .conftest import NANA, cards
from .test_nudges_in_chat import FREE, OM_ACCOUNT


@pytest.fixture(autouse=True)
def with_calls(app):
    app.include_router(calls_router)


def answer(client, talked: bool):
    [message] = [
        m for m in client.get("/v1/chat/messages").json()
        if m["card"] and m["card"]["kind"] == "talked" and m["card"]["answer"] is None
    ]
    return client.post(f"/v1/chat/messages/{message['id']}/talked", json={"talked": talked})


async def test_yes_remembers_when_you_talked(om):
    om.post("/v1/calls", json={"person_id": str(NANA.id)})

    before = datetime.now(UTC)
    answer(om, True)

    last = await talks().last_talked(OM, NANA.id)
    assert last is not None and before <= last <= datetime.now(UTC)


async def test_no_answer_remembers_nothing(om):
    om.post("/v1/calls", json={"person_id": str(NANA.id)})

    answer(om, False)

    assert await talks().last_talked(OM, NANA.id) is None


async def test_someone_you_just_talked_to_is_not_suggested(context, om):
    context.directory.circles[OM] = [NANA, DADI]
    await talks().record(OM, NANA.id, FREE - timedelta(days=1))

    result = await nudge_into_chat(context, OM_ACCOUNT, FREE)

    assert result["picked_person"] == "Dadi"


async def test_the_whole_way_round(context, om):
    context.directory.circles[OM] = [NANA]

    # The agent suggests Nana, Om taps Call, and comes back to the question.
    first = await nudge_into_chat(context, OM_ACCOUNT, FREE)
    [call_card] = [c for c in cards(om) if c["kind"] == "call"]
    assert call_card["nickname"] == "Nana"
    r = om.post("/v1/calls", json={"person_id": str(NANA.id), "nudge_id": first["nudge_id"]})
    assert r.json()["link"] == "tel:+919876543210"
    assert answer(om, True).json()["card"]["answer"] == "yes"

    # The next day there is a free moment again, but they have just talked.
    second = await nudge_into_chat(context, OM_ACCOUNT, FREE + timedelta(days=1))
    assert second["nudge_id"] is None
