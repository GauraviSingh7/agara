"""A place as each of the two people is shown it, and as their calendar has it."""

from datetime import timedelta

import pytest

from app.features.moments.models import Moment, Place, now
from app.features.moments.place_out import location_of, place_out

from .conftest import DADI, OM, RIYA


@pytest.mark.parametrize(
    "kind, mine, theirs",
    [("my_home", "my_home", "their_home"), ("their_home", "their_home", "my_home")],
)
def test_a_home_is_seen_from_the_viewers_side(kind, mine, theirs):
    assert place_out("in_person", Place(kind), is_asker=True).kind == mine
    assert place_out("in_person", Place(kind), is_asker=False).kind == theirs


def test_two_places_get_no_map_link_and_no_city_is_added():
    two = place_out("in_person", Place("named", "Blue Tokai or Third Wave"), is_asker=True)
    assert two.words and two.map_url is None
    one = place_out("in_person", Place("named", "Lodhi Garden"), is_asker=True)
    assert one.map_url.endswith("query=Lodhi+Garden")


def test_a_call_has_no_place():
    assert place_out("meet", None, is_asker=True) is None


@pytest.mark.parametrize(
    "kind, other_id, words",
    [
        ("my_home", RIYA, "Om's home"),
        ("their_home", RIYA, "Riya's home"),
        ("their_home", None, "Dadi's home"),
        ("open", RIYA, None),
    ],
)
async def test_the_calendar_names_whose_home(context, kind, other_id, words):
    moment = Moment(
        asker_id=OM,
        person_id=DADI.id,
        other_id=other_id,
        minutes=90,
        way="in_person",
        windows=[],
        options=[now()],
        expires_at=now() + timedelta(days=1),
        place=Place(kind),
    )
    assert await location_of(context, moment) == words
