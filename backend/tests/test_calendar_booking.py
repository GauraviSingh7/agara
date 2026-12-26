"""An agreed call is in both calendars, and leaves both. Google is a stand-in here."""

import asyncio
import json
from datetime import UTC, datetime, timedelta
from uuid import UUID

import httpx
import pytest

from app.calendar.calendars import GoogleCalendars
from app.features.moments.models import Moment

START = datetime(2026, 12, 27, 5, 30, tzinfo=UTC)
MEET = "https://meet.google.com/abc-defg-hij"
OM, RIYA = UUID(int=1), UUID(int=2)


class Google:
    """One calendar for each token, as Google keeps them.

    An invitation from someone unknown is `hidden`: no list shows it, as we saw on the real one.
    """

    def __init__(self):
        self.shows_invitations = False
        self.calendars: dict[str, dict[str, dict]] = {"om": {}, "riya": {}}
        self.calls: list[tuple[str, str, dict]] = []
        self.is_down_for: str | None = None

    def __call__(self, request: httpx.Request) -> httpx.Response:
        who = request.headers["Authorization"].removeprefix("Bearer ")
        params, name = dict(request.url.params), request.url.path.rsplit("/", 1)[1]
        self.calls.append((who, f"{request.method} {name}", params))
        events = self.calendars[who]
        if who == self.is_down_for:
            return httpx.Response(503)
        if request.method == "GET":
            uid = params.get("iCalUID")
            shown = [e for e in events.values() if not e.get("hidden")]
            found = [e for e in shown if uid in (None, e["iCalUID"])]
            return httpx.Response(200, json={"items": found})
        if request.method == "DELETE":
            return httpx.Response(204 if events.pop(name, None) else 410)
        event = json.loads(request.content)
        if event["id"] in events:
            return httpx.Response(409)
        event["iCalUID"] = f"{event['id']}@google.com"
        if "createRequest" in event["conferenceData"]:
            event["conferenceData"] = {"conferenceId": "abc-defg-hij"}
        event["hangoutLink"] = MEET
        for guest in event.get("attendees", []):
            theirs = self.calendars[guest["email"].split("@")[0]]
            theirs[event["id"]] = event | {"hidden": not self.shows_invitations}
        events[event["id"]] = event
        return httpx.Response(200, json=event)


def seen(server: Google, who: str) -> list[dict]:
    return [event for event in server.calendars[who].values() if not event.get("hidden")]


@pytest.fixture
def google(monkeypatch):
    monkeypatch.setattr("app.calendar.calendars.INVITATION_TAKES", 0)
    server, real = Google(), httpx.AsyncClient
    transport = httpx.MockTransport(server)
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: real(**kw, transport=transport))
    return server


def calendars(**tokens) -> GoogleCalendars:
    connected = {OM: "om", RIYA: "riya"} if not tokens else tokens["connected"]

    async def token(user_id):
        return connected.get(user_id)

    async def email(user_id):
        return f"{connected[user_id]}@example.com" if user_id in connected else None

    return GoogleCalendars(token, email)


def moment(**fields) -> Moment:
    usual = dict(minutes=20, way="meet", windows=[], options=[START], state="agreed")
    usual |= dict(chosen_start=START, join_url=MEET, expires_at=START + timedelta(days=1))
    return Moment(asker_id=OM, person_id=UUID(int=9), **{"other_id": RIYA} | usual | fields)


def test_the_call_is_in_both_calendars_with_one_link(google):
    assert asyncio.run(calendars().book(moment())) == MEET
    [om], [riya] = seen(google, "om"), seen(google, "riya")
    for name in ("start", "end", "summary", "hangoutLink", "conferenceData"):
        assert om[name] == riya[name]
    # Riya is a guest of Om's event too, so Meet lets them in.
    assert om["attendees"] == [{"email": "riya@example.com"}] and "attendees" not in riya


def test_an_invitation_that_did_arrive_is_not_doubled(google):
    google.shows_invitations = True
    asyncio.run(calendars().book(moment()))
    assert len(seen(google, "riya")) == 1


def test_booking_twice_adds_nothing(google):
    call = moment()
    asyncio.run(calendars().book(call))
    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(calendars().book(call))
    assert len(seen(google, "om")) == len(seen(google, "riya")) == 1


def test_the_call_stands_when_the_other_calendar_is_down(google):
    google.is_down_for = "riya"
    assert asyncio.run(calendars().book(moment())) == MEET
    assert len(seen(google, "om")) == 1 and seen(google, "riya") == []


@pytest.mark.parametrize("user_id, who", [(OM, "om"), (RIYA, "riya")])
def test_one_connected_calendar_is_enough_for_a_link(google, user_id, who):
    connected, call = calendars(connected={user_id: who}), moment()
    assert asyncio.run(connected.book(call)) == MEET
    assert {name: len(events) for name, events in google.calendars.items()} == {
        name: int(name == who) for name in ("om", "riya")
    }
    asyncio.run(connected.cancel(call))
    assert google.calendars[who] == {}


@pytest.mark.parametrize("broken, left", [(OM, "riya"), (RIYA, "om")])
def test_a_sign_in_that_ran_out_does_not_stop_the_other(google, broken, left):
    works = calendars()
    fine = works.token_provider

    async def token(user_id):
        if user_id == broken:
            raise httpx.ConnectError("no")
        return await fine(user_id)

    works.token_provider = token
    assert asyncio.run(works.book(moment())) == MEET
    assert len(google.calendars[left]) == 1


def test_nobody_connected_and_someone_with_no_app(google):
    assert asyncio.run(calendars(connected={}).book(moment())) is None
    assert google.calls == []
    assert asyncio.run(calendars().book(moment(other_id=None))) == MEET
    assert google.calendars["riya"] == {}


def test_cancelling_empties_both_and_tells_guests_once(google):
    call = moment()
    asyncio.run(calendars().book(call))
    asyncio.run(calendars().cancel(call))
    assert seen(google, "om") == seen(google, "riya") == []
    deleted = [(who, params) for who, what, params in google.calls if what.startswith("DELETE")]
    assert deleted == [("om", {"sendUpdates": "all"}), ("riya", {"sendUpdates": "none"})]


def test_one_calendar_that_is_down_does_not_keep_the_call_in_the_other(google):
    call = moment()
    asyncio.run(calendars().book(call))
    google.is_down_for = "om"
    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(calendars().cancel(call))
    assert seen(google, "riya") == []


def test_a_moved_call_gets_a_new_event(google):
    call = moment()
    asyncio.run(calendars().book(call))
    asyncio.run(calendars().cancel(call))
    asyncio.run(calendars().book(moment(id=call.id, round=2)))
    assert [event["id"] for event in seen(google, "om")] == [f"{call.id.hex}002"]
    assert [event["id"] for event in seen(google, "riya")] == [f"{call.id.hex}002c"]


def test_an_older_booking_is_found_by_its_meet_link_and_nothing_else_goes(google):
    theirs = {"id": "dentist", "iCalUID": "dentist"}
    google.calendars["om"] = {
        "old": {"id": "old", "iCalUID": "old", "hangoutLink": MEET},
        "dentist": theirs,
    }
    asyncio.run(calendars().cancel(moment()))
    assert list(google.calendars["om"].values()) == [theirs]


def test_an_event_they_deleted_themselves_is_no_problem(google):
    google.calendars["om"] = {"dentist": {"id": "dentist", "iCalUID": "dentist"}}
    asyncio.run(calendars().cancel(moment()))
    asyncio.run(calendars().cancel(moment(join_url=None)))
    assert list(google.calendars["om"]) == ["dentist"]
