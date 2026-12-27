"""Turns "Sunday evening" into real times to offer. Plain code: no AI ever picks a time.

The hours below are our guess at what suits most families. Tune them once people use it.
"""

from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import date, datetime, time, timedelta, tzinfo
from typing import Literal

from app.features.moments.models import MAX_OPTIONS, Window

Day = Literal[
    "any",
    "today",
    "tomorrow",
    "day_after_tomorrow",
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
    "weekend",
    "this_week",
    "next_week",
]
Part = Literal["any", "morning", "afternoon", "evening", "night"]

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
PARTS: dict[Part, tuple[time, time]] = {
    "any": (time(9), time(21)),
    "morning": (time(8), time(12)),
    "afternoon": (time(12), time(17)),
    "evening": (time(17), time(21)),
    "night": (time(20), time(22)),
}
# Nobody is offered a call outside these hours, wherever they live.
DAY_STARTS, DAY_ENDS = time(8), time(22)
# The start times we offer first.
NICE_HOURS = [19, 11, 17, 10, 20, 16, 12, 18, 9, 21, 15, 14, 13, 8]
# Time to notice the question before the first time on offer.
NOTICE = timedelta(minutes=30)
# When to remind someone who named a day and no hour.
REMIND_AT: dict[Part, time] = {
    "any": time(9),
    "morning": time(9),
    "afternoon": time(14),
    "evening": time(18),
    "night": time(20),
}
STEP = timedelta(minutes=30)
DAYS_AHEAD = 7


@dataclass(frozen=True)
class When:
    """When someone would like to talk, as they said it and before any calendar."""

    day: Day = "any"
    # A date they named, such as the 28th. It matters more than `day`.
    on: date | None = None
    # The last date, for a stretch such as "the first week of January".
    until: date | None = None
    part: Part = "any"
    at: time | None = None
    after: time | None = None
    before: time | None = None
    # Days they ruled out, as in "any day but Monday".
    not_days: tuple[Day, ...] = ()

    @property
    def names_hours(self) -> bool:
        return self.part != "any" or any((self.at, self.after, self.before))


def windows_for(when: When, minutes: int, now: datetime) -> list[Window]:
    """The real stretches of time meant by `when`, from `now` on, in the asker's time zone."""
    length = timedelta(minutes=minutes)
    windows = []
    for day in _days_of(when, now.date()):
        if when.at:
            start = datetime.combine(day, when.at, now.tzinfo)
            end = start + length
        else:
            first, last = PARTS[when.part]
            # "After 6" says more than "evening", and may reach past its end.
            if when.after:
                first, last = when.after, DAY_ENDS
            if when.before:
                last = when.before
            if first >= last and not when.after:
                first = DAY_STARTS
            start = datetime.combine(day, first, now.tzinfo)
            end = datetime.combine(day, last, now.tzinfo)
        start = max(start, now + (timedelta() if when.at else NOTICE))
        if end - start >= length:
            windows.append(Window(start, end))
    if not windows and when.day == "this_week":
        # Late on a Sunday nothing is left of it, and nobody means "never".
        return windows_for(replace(when, day="next_week"), minutes, now)
    return windows


def time_to_remind(when: When, now: datetime) -> datetime | None:
    """None if they said no time at all. It may have passed, if they named one that has."""
    if when == When():
        return None
    days = _days_of(when, now.date())
    if when.before:
        # Early enough to still do it.
        times = [datetime.combine(d, when.before, now.tzinfo) - timedelta(hours=1) for d in days]
    else:
        clock = when.at or when.after or REMIND_AT[when.part]
        times = [datetime.combine(d, clock, now.tzinfo) for d in days]
    if coming := [t for t in times if t > now]:
        return coming[0]
    if when.at or when.after or when.before:
        return times[-1]
    # "Today", said after nine in the morning.
    return (now + timedelta(hours=1)).replace(second=0, microsecond=0)


def span_of(when: When, now: datetime) -> Window:
    """The stretch of a calendar they ask about, from now on. A week, if they said no day."""
    if when.on:
        days = _days_of(when, now.date())
    elif when.day == "any" and when.names_hours:
        days = [now.date()]
    elif when.day in WEEKDAYS:
        days = _days(when.day, now.date())[:1]
    else:
        days = _days(when.day, now.date())

    def on(day: date, clock: time) -> datetime:
        return datetime.combine(day, clock, now.tzinfo)

    start, end = on(days[0], time()), on(days[-1] + timedelta(days=1), time())
    if when.at:
        start = on(days[0], when.at)
        end = start + timedelta(hours=1)
    else:
        if when.part != "any":
            start, end = on(days[0], PARTS[when.part][0]), on(days[-1], PARTS[when.part][1])
        if when.after:
            start = on(days[0], when.after)
        if when.before:
            end = on(days[-1], when.before)
    if start >= end:
        # "After 6, in the afternoon" makes no sense, so show the whole day.
        start, end = on(days[0], time()), on(days[-1] + timedelta(days=1), time())
    return Window(max(start, now), end) if end > now else Window(start, end)


def _days_of(when: When, today: date) -> list[date]:
    if when.on:
        length = (when.until - when.on).days if when.until else 0
        days = [when.on + timedelta(days=n) for n in range(length + 1)]
    else:
        days = _days(when.day, today)
    # "Not Monday" is a Monday in any week, and "not tomorrow" is one date.
    names = {*when.not_days, *(("saturday", "sunday") if "weekend" in when.not_days else ())}
    dates = {day for name in names - {*WEEKDAYS, "weekend"} for day in _days(name, today)}
    return [d for d in days if d not in dates and WEEKDAYS[d.weekday()] not in names]


def _days(day: Day, today: date) -> list[date]:
    def ahead(*numbers: int) -> list[date]:
        return [today + timedelta(days=n) for n in numbers]

    weekday = today.weekday()
    match day:
        case "today":
            return ahead(0)
        case "tomorrow":
            return ahead(1)
        case "day_after_tomorrow":
            return ahead(2)
        case "weekend":
            # On a Sunday, today is still the weekend.
            return ahead(0) if weekday == 6 else ahead(5 - weekday, 6 - weekday)
        case "this_week":
            return ahead(*range(7 - weekday))
        case "next_week":
            return ahead(*range(7 - weekday, 14 - weekday))
        case "any":
            return ahead(*range(DAYS_AHEAD))
    # "Sunday" said on a Sunday could be today or next week. Times that passed are dropped later.
    gap = (WEEKDAYS.index(day) - weekday) % 7
    return ahead(gap, 7) if gap == 0 else ahead(gap)


def times_to_offer(
    windows: Iterable[Window],
    minutes: int,
    zones: Iterable[tzinfo],
    limit: int = MAX_OPTIONS,
    is_meeting: bool = False,
) -> list[datetime]:
    """Up to three start times, on different days where possible, soonest first.

    `zones` are the time zones of both people, the asker's first, so nobody is asked to talk
    at 3 in the morning. A meeting is long and its hours are narrow, so for a lunch, times that
    overlap are better than a single one.
    """
    length = timedelta(minutes=minutes)
    zones = list(zones)
    by_day: dict[date, list[datetime]] = {}
    for window in windows:
        # A calendar may answer in UTC. Days and hours are counted as the asker sees them.
        here = Window(window.start.astimezone(zones[0]), window.end.astimezone(zones[0]))
        for start in _starts(here, length):
            if all(_is_daytime(start.astimezone(zone), length) for zone in zones):
                by_day.setdefault(start.date(), []).append(start)
    every = sorted(start for starts in by_day.values() for start in starts)
    for starts in by_day.values():
        starts.sort(key=lambda start: (NICE_HOURS.index(start.hour), start.minute))

    chosen: list[datetime] = []
    # One from each day first, then a second from each, and so on.
    while len(chosen) < limit and any(by_day.values()):
        for day in sorted(by_day):
            fits = [s for s in by_day[day] if all(abs(s - c) >= length + STEP for c in chosen)]
            by_day[day] = fits[1:]
            if fits and len(chosen) < limit:
                chosen.append(fits[0])
    if is_meeting and len(chosen) == 1:
        chosen += [start for start in every if start != chosen[0]][: limit - 1]
    return sorted(chosen)


def usual_windows(when: When, windows: list[Window], zone: tzinfo) -> list[Window]:
    """The hours that a habit such as "evenings" or "after 8 on Sundays" covers, on every day these
    windows touch. `zone` is where the person with the habit lives."""
    if not windows:
        return []
    first, last = PARTS[when.part] if when.part != "any" else (DAY_STARTS, DAY_ENDS)
    if when.at:
        first, last = when.at, (datetime.combine(date.min, when.at) + timedelta(hours=1)).time()
    elif when.after or when.before:
        first = when.after or first
        last = when.before or DAY_ENDS
    day = min(window.start for window in windows).astimezone(zone).date()
    end = max(window.end for window in windows).astimezone(zone).date()
    found = []
    while day <= end:
        name = WEEKDAYS[day.weekday()]
        kinds = {name, "weekend"} if day.weekday() >= 5 else {name}
        if first < last and when.day in {"any", *kinds} and not kinds & set(when.not_days):
            found.append(
                Window(datetime.combine(day, first, zone), datetime.combine(day, last, zone))
            )
        day += timedelta(days=1)
    return found


def quiet_windows(windows: list[Window], quiet: tuple[time, time], zone: tzinfo) -> list[Window]:
    """The quiet hours on every day these windows touch. They may pass midnight."""
    if not windows or quiet[0] == quiet[1]:
        return []
    begins, ends = quiet
    # The night before the first day can still reach into it.
    day = min(window.start for window in windows).astimezone(zone).date() - timedelta(days=1)
    last = max(window.end for window in windows).astimezone(zone).date()
    found = []
    while day <= last:
        until = day if begins < ends else day + timedelta(days=1)
        found.append(
            Window(datetime.combine(day, begins, zone), datetime.combine(until, ends, zone))
        )
        day += timedelta(days=1)
    return found


def _starts(window: Window, length: timedelta) -> list[datetime]:
    """Every half hour that fits. If none does, the roundest time that does, as for "at 7:15"."""
    for step in (STEP, timedelta(minutes=5), timedelta(minutes=1)):
        found = []
        start = _round_up(window.start, step)
        while start + length <= window.end:
            found.append(start)
            start += step
        if found:
            return found
    return []


def _round_up(moment: datetime, step: timedelta) -> datetime:
    midnight = moment.replace(hour=0, minute=0, second=0, microsecond=0)
    return moment + (midnight - moment) % step


def _is_daytime(start: datetime, length: timedelta) -> bool:
    end = start + length
    return (
        start.time() >= DAY_STARTS
        and end.date() == start.date()
        and end.time() <= DAY_ENDS
        and start.hour in NICE_HOURS
    )
