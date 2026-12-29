"""Calendars for the people of the demo: a made-up week that repeats, and what is booked since.

They answer like Google's would, so the agents work around them. A call gets a stand-in for its
Google Meet link: a page of ours, as a made-up address at Google could be somebody's real meeting.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from uuid import UUID

from app.features.moments.models import Moment, Window, without
from app.voice.context import INDIA

from .events import CalendarEvent

OWN_MINUTES = 20
WEEKDAYS = (0, 1, 2, 3, 4)


@dataclass(frozen=True)
class Weekly:
    """Something they do on these days every week. Monday is 0."""

    title: str
    days: tuple[int, ...]
    start: time
    end: time


class SampleCalendars:
    def __init__(self, title_of: Callable[[Moment], Awaitable[str]], address: str):
        self._title_of, self._address = title_of, address.rstrip("/")
        self._weeks: dict[UUID, tuple[Weekly, ...]] = {}
        self._added: dict[UUID, dict[UUID, CalendarEvent]] = {}

    def fill(self, user_id: UUID, week: tuple[Weekly, ...]) -> None:
        self._weeks[user_id] = week

    async def free(self, user_id: UUID, windows: list[Window]) -> list[Window]:
        if not windows:
            return []
        span = Window(min(w.start for w in windows), max(w.end for w in windows))
        return without(windows, [Window(e.start, e.end) for e in self._week_in(user_id, span)])

    async def events(self, user_id: UUID, span: Window) -> list[CalendarEvent]:
        added = [e for e in self._added.get(user_id, {}).values() if _is_in(e, span)]
        return sorted([*self._week_in(user_id, span), *added], key=lambda event: event.start)

    async def book(self, moment: Moment) -> str | None:
        slot = moment.slot(moment.chosen_start)
        event = CalendarEvent(title=await self._title_of(moment), start=slot.start, end=slot.end)
        for user_id in {moment.asker_id, moment.other_id} - {None}:
            self._add(user_id, moment.id, event)
        return f"{self._address}/meet/{moment.id.hex[:10]}" if moment.way == "meet" else None

    async def cancel(self, moment: Moment) -> None:
        for user_id in {moment.asker_id, moment.other_id} - {None}:
            await self.remove_own(user_id, moment.id)

    async def dropped(self, moment: Moment) -> dict[UUID, str]:
        return {}

    async def put_back(self, user_id: UUID, moment: Moment) -> None:
        return None

    async def keep_own(
        self, user_id: UUID, key: UUID, title: str, start: datetime, adds: bool = True
    ) -> bool:
        if not adds and key not in self._added.get(user_id, {}):
            return False
        end = start + timedelta(minutes=OWN_MINUTES)
        self._add(user_id, key, CalendarEvent(title=title, start=start, end=end))
        return True

    async def remove_own(self, user_id: UUID, key: UUID) -> None:
        self._added.get(user_id, {}).pop(key, None)

    def _add(self, user_id: UUID, key: UUID, event: CalendarEvent) -> None:
        self._added.setdefault(user_id, {})[key] = event

    def _week_in(self, user_id: UUID, span: Window) -> list[CalendarEvent]:
        day, last = (edge.astimezone(INDIA).date() for edge in (span.start, span.end))
        found = []
        while day <= last:
            found += [
                CalendarEvent(
                    title=item.title,
                    start=datetime.combine(day, item.start, INDIA),
                    end=datetime.combine(day, item.end, INDIA),
                )
                for item in self._weeks.get(user_id, ())
                if day.weekday() in item.days
            ]
            day += timedelta(days=1)
        return [event for event in found if _is_in(event, span)]


def _is_in(event: CalendarEvent, span: Window) -> bool:
    return event.start < span.end and event.end > span.start
