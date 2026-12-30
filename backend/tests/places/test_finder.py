"""What goes to Sarvam, what it costs, and that no session is left behind there."""

import asyncio
import logging

import pytest

from app.features.places.agent import AgentError
from app.features.places.finder import Search, message
from app.voice import budget

from .stand_in import FakeSarvam, found

SEARCH = Search(
    city="Bengaluru",
    areas=("Indiranagar", "Jayanagar"),
    kinds=("cafe", "park_walk", "museum_or_show"),
    needs=frozenset({"jain", "veg", "seating"}),
)
PLACE = {"name": "Chai Ghar", "area": "Koramangala", "kind": "cafe"}


def test_the_message_is_only_city_areas_kinds_and_needs():
    assert message(SEARCH) == (
        "City: Bengaluru\nAreas: Indiranagar; Jayanagar\n"
        "Kinds: cafe, park walk, museum or show\nNeeded: vegetarian, jain"
    )


async def test_a_search_and_its_session_is_deleted():
    sarvam = FakeSarvam(found(PLACE))
    sarvam.statuses = ["queued", "in_progress", "completed"]
    [place] = await sarvam.finder().find(SEARCH)
    assert place.name == "Chai Ghar" and sarvam.asked == [message(SEARCH)]
    assert sarvam.deleted == ["session-1"]
    assert "POST /v1/conversations/session-1/stop" not in sarvam.calls


@pytest.mark.parametrize("broken", ["/v1/responses", "/status", "/response-1"])
async def test_the_session_is_deleted_after_a_failure(broken):
    sarvam = FakeSarvam(found(PLACE))
    sarvam.broken = {broken}
    assert await sarvam.finder().find(SEARCH) == []
    assert sarvam.deleted == ["session-1"]


async def test_an_answer_that_was_not_completed():
    sarvam = FakeSarvam(found(PLACE))
    sarvam.statuses = ["failed"]
    assert await sarvam.finder().find(SEARCH) == []
    assert sarvam.deleted == ["session-1"]


async def test_too_slow_is_stopped_and_deleted():
    sarvam = FakeSarvam()
    sarvam.statuses = ["in_progress"]
    agent = sarvam.agent(most_seconds=0.05, check_every=0.01)
    with pytest.raises(AgentError, match="timeout"):
        await agent.ask("hello")
    assert sarvam.calls[-2:] == [
        "POST /v1/conversations/session-1/stop",
        "DELETE /v1/conversations/session-1",
    ]


async def test_a_cancelled_search_is_still_deleted():
    sarvam = FakeSarvam()
    sarvam.statuses = ["in_progress"]
    task = asyncio.create_task(sarvam.agent(check_every=0.01).ask("hello"))
    await asyncio.sleep(0.05)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert sarvam.deleted == ["session-1"]


async def test_a_delete_that_fails_costs_nobody_the_answer(caplog):
    sarvam = FakeSarvam(found(PLACE))
    sarvam.broken = {"/session-1"}
    with caplog.at_level(logging.INFO, "agara.places"):
        [place] = await sarvam.finder().find(SEARCH)
    assert "purpose=delete_session result=failed" in caplog.text
    assert "secret details" not in caplog.text


async def test_logs_hold_no_area_place_or_need(caplog):
    with caplog.at_level(logging.DEBUG):
        await FakeSarvam(found(PLACE)).finder().find(SEARCH)
        broken = FakeSarvam()
        broken.broken = {"/v1/responses"}
        await broken.finder().find(SEARCH)
    assert "purpose=find_places" in caplog.text and "result=http_500" in caplog.text
    for word in ("Indiranagar", "Bengaluru", "vegetarian", "jain", "Chai", "secret details"):
        assert word not in caplog.text


async def test_over_the_days_money_nothing_is_sent():
    spent = budget.MemorySpend()
    limit = budget.DailyLimit(spent, rupees=3)
    sarvam = FakeSarvam(found(PLACE))
    assert await sarvam.finder(limit).find(SEARCH)
    assert await sarvam.finder(limit).find(SEARCH) == []
    assert len(sarvam.asked) == 1 and list(spent.days.values()) == [budget.FIND_PLACES]


async def test_with_two_areas_a_place_in_either_is_left_out():
    theirs = PLACE | {"name": "Kaapi Mane", "area": "Jayanagar"}
    names = [p.name for p in await FakeSarvam(found(PLACE, theirs)).finder().find(SEARCH)]
    assert names == ["Chai Ghar"]


async def test_with_one_area_its_own_places_are_what_is_wanted():
    alone = Search("Bengaluru", ("Koramangala",), ("cafe",), frozenset())
    assert [p.name for p in await FakeSarvam(found(PLACE)).finder().find(alone)] == ["Chai Ghar"]
