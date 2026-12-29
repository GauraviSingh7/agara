"""Watching a film together: booked at once on Google Meet, for two who both want to see it."""

import asyncio
from datetime import datetime, time, timedelta

import pytest

from app.calendar.titles import title_of
from app.features.moments.models import now
from app.voice.context import INDIA, NoCalendars

from .test_board import PIKU, mine, put_up, shared
from .test_calendar_booking import MEET, calendars, google, moment, seen  # noqa: F401
from .test_links import BINA, asha, bina, cara, client, linked  # noqa: F401


class Calendars(NoCalendars):
    """Makes a Meet link, and keeps what was booked."""

    def __init__(self):
        self.booked, self.busy, self.is_down = [], {}, False

    async def free(self, user_id, windows):
        if self.is_down:
            raise RuntimeError("no answer")
        return [] if self.busy.get(user_id) else windows

    async def book(self, moment):
        self.booked.append(moment)
        return MEET


@pytest.fixture
def meet(client):  # noqa: F811
    client.app.state.voice.calendars = Calendars()
    return client.app.state.voice.calendars


@pytest.fixture
def film(asha, bina, linked):  # noqa: F811
    """On Asha's board, and Bina wants to see it too."""
    item = put_up(asha)
    assert bina("PUT", f"/board/{item}/me-too").status_code == 204
    return item


def watch(account, item, person):
    return account("POST", f"/board/{item}/watch", {"person_id": person})


def cards(account):
    messages = account("GET", "/chat/messages").json()
    return [m["card"] for m in messages if m["card"] and m["card"]["kind"] == "moment"]


def test_both_get_the_time_and_the_link_at_once(asha, bina, linked, film, meet):  # noqa: F811
    hers, theirs = linked
    booked = watch(asha, film, hers)
    assert booked.status_code == 200, booked.text
    assert booked.json()["join_url"] == MEET
    for account, name in ((asha, "Bina di"), (bina, "Asha")):
        [card] = cards(account)
        assert (card["state"], card["way"], card["place"]) == ("agreed", "meet", None)
        assert (card["watching"], card["nickname"], card["join_url"]) == ("Piku", name, MEET)
    assert mine(asha)[0]["me_too"][0]["watch"] == booked.json()
    assert shared(bina)[0]["watch"] == booked.json()


def test_it_is_in_the_evening(asha, linked, film, meet):  # noqa: F811
    watch(asha, film, linked[0])
    [call] = meet.booked
    # Postgres gives times back in UTC, and both of them live in India.
    start = call.chosen_start.astimezone(INDIA)
    assert start > now() and start.time() >= time(17)
    assert (start + timedelta(minutes=call.minutes)).time() <= time(22)


def test_however_often_it_is_booked_once(asha, bina, linked, film, meet):  # noqa: F811
    hers, theirs = linked
    first = watch(bina, film, theirs)
    assert watch(asha, film, hers).json() == watch(bina, film, theirs).json() == first.json()
    # Also from the same film on the other one's own board.
    copy = put_up(bina, title="  piku ")
    asha("PUT", f"/board/{copy}/me-too")
    assert watch(asha, copy, hers).json() == first.json()
    assert len(meet.booked) == 1


def test_once_called_off_it_can_be_booked_again(client, asha, linked, film, meet):  # noqa: F811
    watch(asha, film, linked[0])
    ctx = client.app.state.voice
    client.portal.call(ctx.moments.withdraw, meet.booked[0].id)
    assert mine(asha)[0]["me_too"][0]["watch"] is None
    assert watch(asha, film, linked[0]).status_code == 200
    assert len(meet.booked) == 2


@pytest.mark.parametrize("why", ["busy", "is_down"])
def test_nothing_is_said_without_a_time(asha, bina, linked, film, meet, why):  # noqa: F811
    if why == "busy":
        meet.busy[BINA] = True
    else:
        meet.is_down = True
    refused = watch(asha, film, linked[0])
    assert refused.is_client_error and "couldn't find a time" in refused.json()["detail"]
    assert meet.booked == cards(asha) == cards(bina) == []


def test_without_a_calendar_there_is_a_time_and_no_link(asha, linked, film):  # noqa: F811
    booked = watch(asha, film, linked[0]).json()
    assert booked["join_url"] is None and datetime.fromisoformat(booked["start"]) > now()


def test_only_for_two_who_both_want_to(asha, bina, cara, linked, meet):  # noqa: F811
    hers, theirs = linked
    item = put_up(asha)
    # Bina has not said so yet, and Cara has nothing to do with it.
    assert watch(asha, item, hers).status_code == 404
    assert watch(bina, item, theirs).status_code == 404
    bina("PUT", f"/board/{item}/me-too")
    assert watch(cara, item, theirs).status_code == 404
    asha("PUT", f"/board/{item}", PIKU | {"is_private": True})
    assert watch(asha, item, hers).status_code == 404
    asha("PUT", f"/board/{item}", PIKU | {"state": "done"})
    assert watch(asha, item, hers).is_client_error
    book = put_up(asha, kind="book")
    bina("PUT", f"/board/{book}/me-too")
    assert watch(asha, book, hers).is_client_error
    assert meet.booked == []


def test_the_calendar_says_what_they_watch(client, asha, linked, film, meet):  # noqa: F811
    watch(asha, film, linked[0])
    ctx = client.app.state.voice
    assert client.portal.call(title_of, ctx, meet.booked[0]) == "Watch Piku: Asha & Bina"


def test_the_event_describes_it_for_both(google):  # noqa: F811
    asyncio.run(calendars().book(moment(watching="Piku")))
    [om], [riya] = seen(google, "om"), seen(google, "riya")
    assert om["description"] == riya["description"] == "Watching Piku together on Google Meet."
    assert om["hangoutLink"] == riya["hangoutLink"] == MEET
