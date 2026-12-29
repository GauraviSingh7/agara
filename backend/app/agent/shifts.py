"""Moving a call from where it is: "an hour later", "make it earlier", "same time on Monday".

The AI is not told of the clock arithmetic, and offered later times for "earlier". Code knows when
the call is, so it works these out exactly.
"""

import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from app.voice.context import Person

from .names import names_in
from .plain_words import known_words
from .punjabi import in_hindi
from .times import When

_EARLIER = {"earlier", "early", "sooner", "prepone", "preponed", "pehle", "pahle", "jaldi"}
_EARLIER |= {"back", "पहले", "जल्दी", "पीछे"}
_LATER = {"later", "late", "postpone", "push", "delay", "baad", "aage", "der", "बाद", "आगे", "देर"}
# With these it is about changing something. "Later" alone puts the whole matter off.
_CHANGES = {"make", "move", "push", "shift", "prepone", "postpone", "delay", "bring", "start", "do"}
_CHANGES |= {
    "kar",
    "karo",
    "kardo",
    "karna",
    "rakho",
    "rakh",
    "badal",
    "khiska",
    "कर",
    "करो",
    "रखो",
}
_ALSO = {"can", "could", "we", "you", "i", "it", "that", "this", "the", "call", "please", "by", "a"}
_ALSO |= {
    "an",
    "bit",
    "little",
    "to",
    "at",
    "then",
    "instead",
    "maybe",
    "how",
    "about",
    "lets",
    "be",
}
_ALSO |= {
    "let",
    "s",
    "with",
    "time",
    "slot",
    "want",
    "like",
    "would",
    "d",
    "my",
    "our",
    "for",
    "of",
}
_ALSO |= {"half", "one", "couple", "hour", "hours", "hr", "hrs", "min", "mins", "minute", "minutes"}
_ALSO |= {
    "ek",
    "aadha",
    "aadhe",
    "ghanta",
    "ghante",
    "minat",
    "do",
    "de",
    "dijiye",
    "sakte",
    "sakta",
}
_ALSO |= {
    "hai",
    "hain",
    "ho",
    "thoda",
    "thodi",
    "isko",
    "use",
    "ko",
    "ki",
    "ka",
    "ke",
    "mein",
    "aur",
}
_ALSO |= {"wali", "wala", "kya", "hum", "main", "se", "saath", "एक", "आधा", "आधे", "घंटा", "घंटे"}
_ALSO |= {
    "मिनट",
    "थोड़ा",
    "थोड़ी",
    "इसे",
    "कॉल",
    "को",
    "की",
    "का",
    "के",
    "में",
    "दो",
    "है",
    "क्या",
    "हम",
    "से",
}
_ALSO |= {"सकते", "और", "वाली", "दीजिए", "साथ"}

_HALF = re.compile(r"\bhalf\s+an?\s+hour\b|\baadh[ae]\s+ghant|आध[ाे]\s+घंट", re.IGNORECASE)
_NUMBER = re.compile(r"(?P<number>\d{1,3})\s*(?P<unit>min|hour|hr|ghant|मिनट|घंट)", re.IGNORECASE)
_ONE = re.compile(r"\b(an|one|ek)\s+(hour|ghant)|एक\s+घंट", re.IGNORECASE)
NEARBY = timedelta(hours=3)
_SAME_TIME = re.compile(
    r"\bsame\s+(time|hour)\b|\busi\s+(time|samay|waqt)|उसी\s+(समय|वक़्त|वक्त|टाइम)", re.IGNORECASE
)


@dataclass(frozen=True)
class Shift:
    side: Literal["earlier", "later"]
    # None for just "earlier".
    by: timedelta | None = None


def shift_said(said: str, people: list[Person]) -> Shift | None:
    """Only when there is nothing else in it. "Later today" or "after lunch" is for the AI."""
    words = known_words(said)
    for form in names_in(said, people):
        words -= known_words(form)
    sides = {"earlier": bool(words & _EARLIER), "later": bool(words & _LATER)}
    by = _amount(said)
    if sides["earlier"] == sides["later"]:
        return None
    if not (words & _CHANGES or by or words & {"bit", "little", "thoda", "thodi", "थोड़ा", "थोड़ी"}):
        return None
    known = _EARLIER | _LATER | _CHANGES | _ALSO
    if any(word not in known and not word.isdigit() for word in words):
        return None
    return Shift("earlier" if sides["earlier"] else "later", by)


def says_same_time(said: str) -> bool:
    return _SAME_TIME.search(in_hindi(said)) is not None


def shifted(shift: Shift, options: list[datetime], minutes: int) -> list[When]:
    """When that would be, the exact time first and then anything on that side of the day.
    `options` is when it is now, or could be, on the clock of whoever says it."""
    first, last = min(options), max(options)
    found = []
    if shift.by and first == last:
        there = first - shift.by if shift.side == "earlier" else first + shift.by
        found.append(When(on=there.date(), at=there.time()))
    if shift.side == "earlier":
        # The hours just before it, and only then the rest of that day.
        near = first - NEARBY
        if near.date() == first.date():
            found.append(When(on=first.date(), after=near.time(), before=first.time()))
        return [*found, When(on=first.date(), before=first.time())]
    end = last + timedelta(minutes=minutes)
    if (end + NEARBY).date() == last.date():
        found.append(When(on=last.date(), after=end.time(), before=(end + NEARBY).time()))
    if end.date() == last.date():
        found.append(When(on=last.date(), after=end.time()))
    return found


def shifted_reminder(shift: Shift, at: datetime) -> datetime:
    by = shift.by or timedelta(hours=1)
    return at - by if shift.side == "earlier" else at + by


def _amount(said: str) -> timedelta | None:
    said = in_hindi(said)
    if _HALF.search(said):
        return timedelta(minutes=30)
    if found := _NUMBER.search(said):
        is_minutes = found["unit"].casefold() in ("min", "मिनट")
        return timedelta(minutes=int(found["number"]) * (1 if is_minutes else 60))
    return timedelta(hours=1) if _ONE.search(said) else None
