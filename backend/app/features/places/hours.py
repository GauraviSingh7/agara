"""Opening hours, read from a line a web page wrote: "9am-6pm, closed Friday".

Only the simple ways of writing it are read. Anything else, even one word we don't expect, is
unknown: guessing could send two people to a closed door.
"""

import re

from .models import Hours, Stretch

_DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
_DAY_NAME = r"(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|satur|sat|sun)(?:day)?s?"
_TIME = r"(\d{1,2})(?:[:.](\d{2}))? ?(am|pm)?"
_STRETCH = rf"{_TIME} ?- ?{_TIME}"
_CLOSED = rf"closed (?:on |every )?({_DAY_NAME}(?:(?: ?, ?| and | & ){_DAY_NAME})*)"
_STRETCHES = rf"{_STRETCH}(?:(?: ?[,&/] ?| and ){_STRETCH})*"
_LINE = re.compile(rf"(?:{_CLOSED}[ ,.;]*)?({_STRETCHES})(?:[ ,.;(]*{_CLOSED}\)?)?")
# Words that add nothing to "these are the hours, every day".
_FILLER = re.compile(
    r"\b(?:opening hours|open|opens|timings?|hours|daily|every ?day|all days|all week"
    r"|7 days a week|from|mon(?:day)? ?- ?sun(?:day)?)\b"
)
_AFTER = _LINE.groups
_ALL_DAY = re.compile(r"(?:open )?(?:24 ?hours|24 ?[x/] ?7)(?: a day| daily| all days)?")


def read_hours(line: str) -> Hours | None:
    """The same hours for each day but those it says are closed. None when not that simple."""
    text = " ".join(line.casefold().split())
    text = re.sub(r"\b([ap])\.m\.?", r"\1m", text)
    text = re.sub(r"[–—~]| to | till | until ", "-", text)
    text = re.sub(r"\b(?:12 )?noon\b", "12 pm", text)
    text = re.sub(r"\b(?:12 )?midnight\b", "12 am", text)
    if _ALL_DAY.fullmatch(text):
        return (((Stretch(0, 24 * 60),),)) * 7
    text = _FILLER.sub(" ", text)
    # A colon that is not inside a time, and the dots people put between things.
    text = re.sub(r"(?<!\d):|:(?!\d)|[·•|]", " ", text)
    found = _LINE.fullmatch(" ".join(text.split()).strip(" ,.;-"))
    if not found:
        return None
    before, times, after = found.group(1), found.group(2), found.group(_AFTER)
    stretches = tuple(_stretch(one.groups()) for one in re.finditer(_STRETCH, times))
    if None in stretches:
        return None
    named = re.findall(_DAY_NAME, f"{before or ''} {after or ''}")
    closed = {_DAYS.index(day[:3]) for day in named}
    return tuple(() if day in closed else stretches for day in range(7))


def _stretch(parts: tuple[str | None, ...]) -> Stretch | None:
    opens, closes = _minutes(*parts[:3]), _minutes(*parts[3:])
    if opens is None or closes is None or opens == closes:
        return None
    # "11am-12am" closes at midnight, and "6pm-2am" on the next day.
    return Stretch(opens, closes if closes > opens else closes + 24 * 60)


def _minutes(hour: str, minute: str | None, half: str | None) -> int | None:
    """A time of day. "6" alone could be morning or evening, so it needs am, pm or minutes."""
    hours, minutes = int(hour), int(minute or 0)
    if minutes > 59 or not (half or minute):
        return None
    if half:
        if not 1 <= hours <= 12:
            return None
        hours = hours % 12 + (12 if half == "pm" else 0)
    elif hours > 23:
        return None
    return hours * 60 + minutes
