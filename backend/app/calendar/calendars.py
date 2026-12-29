"""
`Calendars` for Om's VoiceContext (features/moments/service.py).

Three concrete implementations:
- NoCalendars: returns windows unchanged, book returns None (SRS default)
- MockCalendars: reuses the existing mock_freebusy pattern for dev + tests
- GoogleCalendars: calls Google Calendar v3 (freeBusy + events.insert with
  conferenceData.createRequest for a Meet link). Takes a token_provider
  callback that returns an access token for a given user_id (refresh
  happens inside the token store).
"""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta, tzinfo
from typing import Protocol, TypeVar
from uuid import UUID

import httpx

from app.calendar.events import CalendarEvent
from app.calendar.freebusy import get_calendar_client
from app.features.moments.models import Moment, Window

# `chosen_start` is None until a time is agreed; GoogleCalendars.book assumes
# the caller is Om's moments.service._book, which only invokes it after
# moment.state == "agreed" (so `chosen_start` is always set there).


# --- Protocol ---------------------------------------------------------------
class Calendars(Protocol):
    async def free(self, user_id: UUID, windows: list[Window]) -> list[Window]: ...
    async def book(self, moment: Moment) -> str | None: ...
    async def cancel(self, moment: Moment) -> None: ...
    async def dropped(self, moment: Moment) -> dict[UUID, str]: ...
    async def put_back(self, user_id: UUID, moment: Moment) -> None: ...
    async def events(self, user_id: UUID, span: Window) -> list[CalendarEvent] | None: ...
    async def keep_own(
        self, user_id: UUID, key: UUID, title: str, start: datetime, adds: bool = True
    ) -> bool: ...
    async def remove_own(self, user_id: UUID, key: UUID) -> None: ...


# --- No calendar: everyone is free, no Meet link ----------------------------
class NoCalendars:
    """Default when no calendar is connected (SRS update: "return unchanged")."""

    async def free(self, user_id: UUID, windows: list[Window]) -> list[Window]:
        return windows

    async def book(self, moment: Moment) -> str | None:
        return None

    async def cancel(self, moment: Moment) -> None:
        return None

    async def dropped(self, moment: Moment) -> dict[UUID, str]:
        return {}

    async def put_back(self, user_id: UUID, moment: Moment) -> None:
        return None

    async def events(self, user_id: UUID, span: Window) -> list[CalendarEvent] | None:
        return None

    async def keep_own(
        self, user_id: UUID, key: UUID, title: str, start: datetime, adds: bool = True
    ) -> bool:
        return False

    async def remove_own(self, user_id: UUID, key: UUID) -> None:
        return None


# --- Mock: deterministic pattern for dev ------------------------------------
class MockCalendars:
    """Uses the existing mock_freebusy pattern."""

    def __init__(self):
        self._client = get_calendar_client()

    async def free(self, user_id: UUID, windows: list[Window]) -> list[Window]:
        if not windows:
            return []
        lo = min(w.start for w in windows)
        hi = max(w.end for w in windows)
        fb = self._client.get_free_slots(user_id, lo, hi)
        result: list[Window] = []
        for w in windows:
            for s in fb.slots:
                start = max(w.start, s.start)
                end = min(w.end, s.end)
                if start < end:
                    result.append(Window(start=start, end=end))
        return result

    async def book(self, moment: Moment) -> str | None:
        # The mock does not generate a Meet link; the asker pastes one (SRS).
        return None

    async def cancel(self, moment: Moment) -> None:
        return None

    async def dropped(self, moment: Moment) -> dict[UUID, str]:
        return {}

    async def put_back(self, user_id: UUID, moment: Moment) -> None:
        return None

    async def events(self, user_id: UUID, span: Window) -> list[CalendarEvent] | None:
        return None

    async def keep_own(
        self, user_id: UUID, key: UUID, title: str, start: datetime, adds: bool = True
    ) -> bool:
        return False

    async def remove_own(self, user_id: UUID, key: UUID) -> None:
        return None


# --- Google: real API calls -------------------------------------------------
T = TypeVar("T")
TokenProvider = Callable[[UUID], Awaitable[str | None]]

GOOGLE_API = "https://www.googleapis.com"
log = logging.getLogger("agara.calendar")
# Both match the reminder in the chat (scheduler/before_call.py).
REMINDER_MINUTES = 15
REMINDER_TO_MEET = 60
# Enough for a full week.
MOST_EVENTS = 100
# How long a call takes that only one of the two has in their calendar.
OWN_MINUTES = 20
# Seconds until an invitation shows in a guest's calendar, for those where it does.
INVITATION_TAKES = 2.0


@dataclass
class GoogleCalendars:
    """
    Google Calendar v3 for `free` (freeBusy) and `book` (events.insert with
    conferenceData). `token_provider(user_id)` returns a fresh access token or
    None if that user hasn't connected their calendar yet (then `free` returns
    the windows unchanged and `book` returns None).

    Needs httpx (already in pyproject.toml). The real token refresh and storage
    live in `app.calendar.tokens` (see also migration 0020_calendar_accounts.sql).
    """

    token_provider: TokenProvider
    # The signed-in Google account email for the "other" user, when known.
    # Passed as an attendee so a booked event shows on both calendars when the
    # other person has also connected Google. Keyed by app user_id.
    email_lookup: Callable[[UUID], Awaitable[str | None]] = field(
        default_factory=lambda: _no_email
    )
    # Where a meeting is, in words both can read. A home needs its owner's name, which this file
    # doesn't know.
    place_lookup: Callable[[Moment], Awaitable[str | None]] = field(
        default_factory=lambda: _place_words
    )
    # Google refused a key it gave (401): forget it, so the next one is fresh.
    on_refused: Callable[[UUID], None] = field(default=lambda _user_id: None)
    # What the event is called, such as "Call with Dadi"; without it, "Agara call". Last, as the
    # fields before it are given in order.
    title_lookup: Callable[[Moment], Awaitable[str | None]] = field(
        default_factory=lambda: _no_title
    )

    async def _with_token(self, user_id: UUID, use: Callable[[str], Awaitable[T]]) -> T | None:
        """None if no calendar is linked. A refused key is renewed once, which also notices a link
        cancelled at Google, and then counts as none linked."""
        token = await self.token_provider(user_id)
        if token is None:
            return None
        try:
            return await use(token)
        except httpx.HTTPStatusError as error:
            if error.response.status_code != 401:
                raise
            self.on_refused(user_id)
            token = await self.token_provider(user_id)
            return None if token is None else await use(token)

    async def free(self, user_id: UUID, windows: list[Window]) -> list[Window]:
        if not windows:
            return []
        lo = min(w.start for w in windows)
        hi = max(w.end for w in windows)
        busy = await self._with_token(user_id, lambda token: _freebusy(token, lo, hi))
        if busy is None:
            # Not connected — the plan says "return unchanged".
            return windows
        return _subtract_busy(windows, busy)

    async def book(self, moment: Moment) -> str | None:
        """Add the call to the calendar of each of the two who has connected one."""
        if moment.chosen_start is None:
            return None  # Om's _book only calls us for agreed moments
        connected = await self._connected(moment)
        if not connected:
            return None
        (_, host), *guests = connected
        emails = [await self.email_lookup(user_id) for user_id, _ in guests]
        event = await _insert_event(
            token=host,
            details=await self._details(moment),
            attendees=[{"email": email} for email in emails if email],
            event_id=_event_id(moment),
        )
        for _, token in guests:
            try:
                await _add_for_guest(token, moment, event)
            except Exception as error:  # noqa: BLE001
                # They still have the invitation by email, and the link in their chat.
                log.error("adding to the other calendar failed: %s", type(error).__name__)
        return event.get("hangoutLink")

    async def cancel(self, moment: Moment) -> None:
        """Remove the call from both calendars. Google tells everyone who was invited."""
        if moment.chosen_start is None:
            return
        failed = None
        for place, (_, token) in enumerate(await self._connected(moment)):
            try:
                # Only the first tells people. The other person's own event goes quietly.
                await _remove(token, moment, tells_guests=place == 0)
            except Exception as error:  # noqa: BLE001
                # One calendar that can't be reached must not keep the call in the other.
                failed = error
        if failed:
            raise failed

    async def dropped(self, moment: Moment) -> dict[UUID, str]:
        """Who took a booked call out of their own calendar, and Google's mark of when.

        Only a clear sign counts. An event Google has never heard of may be a calendar that was
        connected later.
        """
        gone = {}
        for user_id, token in await self._connected(moment):
            event = await _own_or_invited(token, moment)
            if event and _is_dropped(event):
                gone[user_id] = event.get("updated", "")
        return gone

    async def put_back(self, user_id: UUID, moment: Moment) -> None:
        """Undo a deletion, for someone who wants to keep the call after all."""
        import httpx

        token = await self.token_provider(user_id)
        event = token and await _own_or_invited(token, moment)
        if not event or not _is_dropped(event):
            return
        events = f"{GOOGLE_API}/calendar/v3/calendars/primary/events"
        headers = {"Authorization": f"Bearer {token}"}
        async with httpx.AsyncClient(timeout=10.0, headers=headers) as client:
            if event.get("organizer", {}).get("self"):
                r = await client.patch(
                    f"{events}/{event['id']}",
                    params={"sendUpdates": "all"},
                    json={"status": "confirmed"},
                )
                r.raise_for_status()
                if event["id"] == _event_id(moment):
                    # Deleting it took the invitations away too.
                    for other, theirs in await self._connected(moment):
                        if other != user_id:
                            await _add_for_guest(theirs, moment, event)
            else:
                # An invitation they turned down stays hidden, so they get an event of their own.
                await _insert_own(client, moment, event)

    async def _details(self, moment: Moment) -> dict:
        """What the event says. A meeting has a place and no Meet link."""
        details = {
            "summary": await self.title_lookup(moment)
            or ("Agara meeting" if moment.is_meeting else "Agara call"),
            "start": {"dateTime": moment.chosen_start.isoformat()},
            "end": {
                "dateTime": (
                    moment.chosen_start + timedelta(minutes=moment.minutes)
                ).isoformat()
            },
            # On the asker's own calendar. Google gives guests their default reminders instead.
            "reminders": _popup(moment),
        }
        if moment.watching:
            details["description"] = f"Watching {moment.watching} together on Google Meet."
        if not moment.is_meeting:
            meet = {"type": "hangoutsMeet"}
            request = {"requestId": str(moment.id), "conferenceSolutionKey": meet}
            return details | {"conferenceData": {"createRequest": request}}
        if location := await self.place_lookup(moment):
            details["location"] = location
        if moment.place and moment.place.kind in ("my_home", "their_home"):
            # Others who can see the calendar are not told that they are at home.
            details["visibility"] = "private"
        return details

    async def _connected(self, moment: Moment) -> list[tuple[UUID, str]]:
        """Those of the two with a calendar, and its token. The asker first, as it is their call."""
        found = []
        for user_id in (moment.asker_id, moment.other_id):
            try:
                token = await self.token_provider(user_id) if user_id else None
            except Exception as error:  # noqa: BLE001
                # A sign-in that ran out on one side must not stop the other.
                log.error("no access to a calendar: %s", type(error).__name__)
                continue
            if token:
                found.append((user_id, token))
        return found

    async def events(self, user_id: UUID, span: Window) -> list[CalendarEvent] | None:
        """What is in their own calendar, soonest first. None if none is connected."""
        return await self._with_token(user_id, lambda token: _list_events(token, span))

    async def keep_own(
        self, user_id: UUID, key: UUID, title: str, start: datetime, adds: bool = True
    ) -> bool:
        """An entry for this person alone, such as "Call Nana". `key` finds it again, to move it or
        bring it back. Without `adds`, only one that was there before."""
        token = await self.token_provider(user_id)
        return token is not None and await _keep_own(token, _own_id(key), title, start, adds)

    async def remove_own(self, user_id: UUID, key: UUID) -> None:
        if token := await self.token_provider(user_id):
            await _remove_own(token, _own_id(key))


async def _no_title(_moment: Moment) -> str | None:
    return None


async def _no_email(_user_id: UUID) -> str | None:
    return None


async def _place_words(moment: Moment) -> str | None:
    return moment.place and moment.place.words


def _popup(moment: Moment) -> dict:
    return _popup_before(REMINDER_TO_MEET if moment.is_meeting else REMINDER_MINUTES)


def _popup_before(minutes: int) -> dict:
    return {"useDefault": False, "overrides": [{"method": "popup", "minutes": minutes}]}


# --- HTTP helpers (import httpx lazily so tests don't need network) ---------
async def _freebusy(token: str, lo: datetime, hi: datetime) -> list[Window]:
    """Returns the busy windows for the signed-in user, in UTC."""
    import httpx

    payload = {
        "timeMin": lo.isoformat(),
        "timeMax": hi.isoformat(),
        "items": [{"id": "primary"}],
    }
    async with httpx.AsyncClient(timeout=10.0) as client:
        r = await client.post(
            f"{GOOGLE_API}/calendar/v3/freeBusy",
            headers={"Authorization": f"Bearer {token}"},
            json=payload,
        )
        r.raise_for_status()
        data = r.json()
    busy = data.get("calendars", {}).get("primary", {}).get("busy", [])
    return [
        Window(
            start=datetime.fromisoformat(b["start"].replace("Z", "+00:00")),
            end=datetime.fromisoformat(b["end"].replace("Z", "+00:00")),
        )
        for b in busy
    ]


async def _list_events(token: str, span: Window) -> list[CalendarEvent]:
    import httpx

    params = {
        "timeMin": span.start.isoformat(),
        "timeMax": span.end.isoformat(),
        "singleEvents": "true",  # each day of a weekly event on its own
        "orderBy": "startTime",
        "maxResults": str(MOST_EVENTS),
    }
    async with httpx.AsyncClient(timeout=10.0) as client:
        r = await client.get(
            f"{GOOGLE_API}/calendar/v3/calendars/primary/events",
            headers={"Authorization": f"Bearer {token}"},
            params=params,
        )
        r.raise_for_status()
        items = r.json().get("items", [])
    return [_event(item, span.start.tzinfo) for item in items if not _was_declined(item)]


def _was_declined(item: dict) -> bool:
    return any(
        guest.get("self") and guest.get("responseStatus") == "declined"
        for guest in item.get("attendees", [])
    )


def _event(item: dict, zone: tzinfo | None) -> CalendarEvent:
    def read(edge: dict) -> datetime:
        if "dateTime" in edge:
            return datetime.fromisoformat(edge["dateTime"])
        # A whole day has a date and no time zone, so it is that day where the person is.
        return datetime.fromisoformat(edge["date"]).replace(tzinfo=zone)

    return CalendarEvent(
        title=item.get("summary", ""),
        start=read(item["start"]),
        end=read(item["end"]),
        all_day="date" in item["start"],
    )


async def _insert_event(
    token: str, details: dict, attendees: list[dict[str, str]], event_id: str
) -> dict:
    """Creates a Google Calendar event, and returns it. A call gets a Meet link with it."""
    import httpx

    event = {"id": event_id, "attendees": attendees, **details}
    params = {"conferenceDataVersion": "1", "sendUpdates": "all"}
    async with httpx.AsyncClient(timeout=10.0) as client:
        r = await client.post(
            f"{GOOGLE_API}/calendar/v3/calendars/primary/events",
            headers={"Authorization": f"Bearer {token}"},
            params=params,
            json=event,
        )
        r.raise_for_status()
        return r.json()


async def _add_for_guest(token: str, moment: Moment, event: dict) -> None:
    """Put the call in a guest's own calendar too, unless the invitation is there already.

    Google hides an invitation from someone they don't know until they answer the email. While it
    is hidden, accepting it or importing a copy over the API answers "ok" and shows nothing. Tried
    on 26 December 2026. So they get an event of their own, with the same Meet link.
    """
    import httpx

    events = f"{GOOGLE_API}/calendar/v3/calendars/primary/events"
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient(timeout=10.0, headers=headers) as client:
        await asyncio.sleep(INVITATION_TAKES)
        r = await client.get(events, params={"iCalUID": event["iCalUID"]})
        r.raise_for_status()
        if r.json().get("items"):
            return
        await _insert_own(client, moment, event)


async def _insert_own(client, moment: Moment, event: dict) -> None:
    shared = (
        "summary",
        "description",
        "start",
        "end",
        "conferenceData",
        "location",
        "visibility",
    )
    own = {name: event[name] for name in shared if name in event}
    # Made with the guest's own token, so the popup is on their phone. Not copied, as Google
    # leaves the asker's reminders out of an invitation.
    own["reminders"] = _popup(moment)
    r = await client.post(
        f"{GOOGLE_API}/calendar/v3/calendars/primary/events",
        params={"conferenceDataVersion": "1", "sendUpdates": "none"},
        json=own | {"id": _guest_event_id(moment)},
    )
    # 409: it is there already.
    if r.status_code != 409:
        r.raise_for_status()


async def _keep_own(token: str, event_id: str, title: str, start: datetime, adds: bool) -> bool:
    import httpx

    events = f"{GOOGLE_API}/calendar/v3/calendars/primary/events"
    headers = {"Authorization": f"Bearer {token}"}
    end = start + timedelta(minutes=OWN_MINUTES)
    event = {
        "summary": title,
        "start": {"dateTime": start.isoformat()},
        "end": {"dateTime": end.isoformat()},
        "reminders": _popup_before(REMINDER_MINUTES),
    }
    async with httpx.AsyncClient(timeout=10.0, headers=headers) as client:
        # Google keeps a deleted one, and this brings it back.
        r = await client.patch(f"{events}/{event_id}", json=event | {"status": "confirmed"})
        if r.status_code == 404:
            if not adds:
                return False
            r = await client.post(events, json=event | {"id": event_id})
        r.raise_for_status()
    return True


async def _remove_own(token: str, event_id: str) -> None:
    import httpx

    url = f"{GOOGLE_API}/calendar/v3/calendars/primary/events/{event_id}"
    async with httpx.AsyncClient(timeout=10.0) as client:
        r = await client.delete(url, headers={"Authorization": f"Bearer {token}"})
        # It was never there, or they deleted it themselves.
        if r.status_code not in (404, 410):
            r.raise_for_status()


async def _own_or_invited(token: str, moment: Moment) -> dict | None:
    """The call as this person's calendar has it, also when they deleted it. Their own event says
    more than the invitation, which may be hidden from them."""
    import httpx

    events = f"{GOOGLE_API}/calendar/v3/calendars/primary/events"
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient(timeout=10.0, headers=headers) as client:
        for event_id in (_guest_event_id(moment), _event_id(moment)):
            r = await client.get(f"{events}/{event_id}")
            if r.status_code == 404:
                continue
            r.raise_for_status()
            return r.json()
    return None


def _is_dropped(event: dict) -> bool:
    """Deleting your own event cancels it. Deleting an invitation answers it with a no, and one that
    is only cancelled was taken away by the other person."""
    if event.get("organizer", {}).get("self"):
        return event.get("status") == "cancelled"
    return any(
        guest.get("self") and guest.get("responseStatus") == "declined"
        for guest in event.get("attendees", [])
    )


def _event_id(moment: Moment) -> str:
    """Ours, so the event can be found again. A new one each round, as Google never reuses one."""
    return f"{moment.id.hex}{moment.round:03d}"


def _own_id(key: UUID) -> str:
    return f"{key.hex}r"


def _guest_event_id(moment: Moment) -> str:
    return f"{_event_id(moment)}c"


async def _remove(token: str, moment: Moment, tells_guests: bool) -> None:
    import httpx

    events = f"{GOOGLE_API}/calendar/v3/calendars/primary/events"
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient(timeout=10.0, headers=headers) as client:

        async def find(**params: str) -> list[dict]:
            r = await client.get(events, params=params)
            r.raise_for_status()
            return r.json().get("items", [])

        found = []
        for event_id in (_event_id(moment), _guest_event_id(moment)):
            found += await find(iCalUID=f"{event_id}@google.com")
        if not found and moment.join_url:
            # Booked before events had our own ID. Its Meet link says which one it is.
            end = moment.chosen_start + timedelta(minutes=moment.minutes)
            at_that_time = await find(
                timeMin=moment.chosen_start.isoformat(),
                timeMax=end.isoformat(),
                singleEvents="true",
            )
            found = [item for item in at_that_time if item.get("hangoutLink") == moment.join_url]
        for item in found:
            r = await client.delete(
                f"{events}/{item['id']}", params={"sendUpdates": "all" if tells_guests else "none"}
            )
            # They may have deleted it themselves.
            if r.status_code not in (404, 410):
                r.raise_for_status()


# --- Pure helpers for mock + test -------------------------------------------
def _subtract_busy(windows: list[Window], busy: list[Window]) -> list[Window]:
    """What is left of `windows` once `busy` is cut out. Same semantics as
    Om's `features/moments/models.without()`."""
    for b in busy:
        pieces: list[Window] = []
        for w in windows:
            if b.end <= w.start or b.start >= w.end:
                pieces.append(w)
                continue
            if b.start > w.start:
                pieces.append(Window(start=w.start, end=b.start))
            if b.end < w.end:
                pieces.append(Window(start=b.end, end=w.end))
        windows = [p for p in pieces if p.start < p.end]
    return windows
