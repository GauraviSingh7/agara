"""One suggestion a day, even when two copies of the app tick at the same moment.

On Fly two machines can run the 15-minute round together. Both read "nothing sent today"
before either writes, so each used to save its own nudge, and the chat showed two cards.
"""

from uuid import UUID

import pytest

from app.core.config import get_settings
from app.features.calls import talks
from app.features.nudges import queries
from app.features.nudges.queries import MemoryNudges
from app.scheduler.nudge_job import nudge_into_chat

from .conftest import cards
from .test_nudges_in_chat import FREE, OM_ACCOUNT


class BothLookFirst(MemoryNudges):
    """Two copies that each read the day before either one writes."""

    async def unasked_on_day(self, owner_id, now):
        return 0

    async def last_for(self, owner_id, person_id):
        return None


async def test_two_copies_ticking_together_give_one_card(context, om):
    queries.use_store(BothLookFirst())

    first = await nudge_into_chat(context, OM_ACCOUNT, FREE)
    second = await nudge_into_chat(context, OM_ACCOUNT, FREE)

    assert first["nudge_id"] == second["nudge_id"]
    assert len(await queries.store().for_owner(OM_ACCOUNT.user_id)) == 1
    assert len(cards(om)) == 1


async def test_the_card_names_whoever_was_saved(context, om):
    """If the second copy picked someone else, its card still matches the saved nudge."""
    queries.use_store(BothLookFirst())
    first = await nudge_into_chat(context, OM_ACCOUNT, FREE)
    saved = await queries.store().get(UUID(first["nudge_id"]))
    # Between the two reads Om talked to that person, so the second copy picks another.
    await talks.store().record(OM_ACCOUNT.user_id, saved.person_id, FREE)

    second = await nudge_into_chat(context, OM_ACCOUNT, FREE)

    assert second["picked_person_id"] == str(saved.person_id)
    [card] = cards(om)
    assert card["person_id"] == str(saved.person_id)


async def test_a_new_day_is_a_new_nudge_even_for_racing_copies(context, om):
    queries.use_store(BothLookFirst())

    today = await nudge_into_chat(context, OM_ACCOUNT, FREE)
    tomorrow = await nudge_into_chat(context, OM_ACCOUNT, FREE.replace(day=26))

    assert today["nudge_id"] != tomorrow["nudge_id"]
    assert len(cards(om)) == 2


@pytest.fixture
def two_a_day():
    settings = get_settings()
    before = settings.daily_nudge_limit
    settings.daily_nudge_limit = 2
    yield
    settings.daily_nudge_limit = before


async def test_room_for_two_a_day_still_gives_two(context, om, two_a_day):
    first = await nudge_into_chat(context, OM_ACCOUNT, FREE)
    second = await nudge_into_chat(context, OM_ACCOUNT, FREE.replace(minute=15))

    assert first["nudge_id"] and second["nudge_id"]
    assert first["nudge_id"] != second["nudge_id"]
    assert len(cards(om)) == 2
