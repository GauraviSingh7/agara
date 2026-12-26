"""What can be told from the words themselves, where the AI often gets it wrong.

More fields in the AI's form made it worse at the ones it had, so these are looked for in code.
They know English, and Hindi in both scripts. For other languages the AI's own answer stands.
"""

import re
from datetime import date, time, timedelta

from app.voice.context import Person

from .times import Day, Part

MAX_DAYS_AHEAD = 60
# The AI mixes up "kal" and "parso" now and then, so these words are settled in code.
NEAR_DAYS: dict[Day, set[str]] = {
    "today": {"today", "tonight", "aaj", "आज"},
    "tomorrow": {"tomorrow", "kal", "कल"},
    "day_after_tomorrow": {"parso", "parson", "परसों"},
}
WEEKDAY_WORDS: dict[Day, set[str]] = {
    "monday": {"monday", "somvaar", "somvar", "somwar", "सोमवार"},
    "tuesday": {"tuesday", "mangalvaar", "mangalvar", "mangalwar", "मंगलवार"},
    "wednesday": {"wednesday", "budhvaar", "budhvar", "budhwar", "बुधवार"},
    "thursday": {"thursday", "guruvaar", "guruvar", "guruwar", "गुरुवार"},
    "friday": {"friday", "shukravaar", "shukravar", "shukrawar", "शुक्रवार"},
    "saturday": {"saturday", "shanivaar", "shanivar", "shaniwar", "शनिवार"},
    "sunday": {"sunday", "ravivaar", "ravivar", "raviwar", "itvaar", "itvar", "itwar"}
    | {"रविवार", "इतवार"},
}
_DAY_OF = {
    word: day
    for day, words in (NEAR_DAYS | WEEKDAY_WORDS | {"weekend": {"weekend"}}).items()
    for word in words
}
# Python counts the vowel signs of Hindi as the end of a word, so "\b" won't do.
_DAY = rf"(?<!\w)(?:{'|'.join(sorted(_DAY_OF, key=len, reverse=True))})(?![\w\u0900-\u097f])"
_DAYS = rf"{_DAY}(?:(?:\s*,\s*|\s+)(?:(?:or|and|ya|aur|या|और)\s+)?{_DAY})*"
# "Not Monday or Tuesday", "any day but Sunday", "Sunday chhod ke", "kal nahi".
_NOT_DAYS = re.compile(
    rf"(?:\b(?:not|except|any\w*(?:\s+\w+)?\s+but|apart\s+from)\s+(?:on\s+)?(?P<after>{_DAYS})"
    rf"|(?P<before>{_DAYS})\s+(?:(?:ko|ke|को|के)\s+)?"
    r"(?:chh?od|nahi|alawa|छोड़|नहीं|अलावा))",
    re.IGNORECASE,
)
_AND = r"(?:\band\b|\baur\b|(?<!\S)और(?!\S)|&)"
# "Every Sunday", "daily", "har roz". Only one call or reminder is ever set up at a time.
_AGAIN_AND_AGAIN = re.compile(
    r"\b(daily|everyday|weekly|monthly|roz|rozana)\b|(?<!\S)(रोज़|रोज|प्रतिदिन)(?!\S)"
    r"|(\b(every|each|har)|(?<!\S)हर)\s+(other\s+)?"
    r"(\w*day|week|weekend|month|morning|afternoon|evening|night|din|haft[ae]|mahin[ae]|subah"
    r"|shaam|raat|\w*vaar\b|दिन|हफ़्त|हफ्त|महीन|सुबह|शाम|रात|सोम|मंगल|बुध|गुरु|शुक्र|शनि|रवि|इतवार)",
    re.IGNORECASE,
)

# "Between 4 and 6", "4 to 6 pm", "5 se 7 ke beech". The AI leaves these out, or keeps one hour.
_HOURS = re.compile(
    r"(?<![\d:/-])(?P<first>\d{1,2})(:(?P<minutes>[0-5]\d))?\s*(?P<half>am|pm|baje|बजे)?"
    r"\s*(-|–|and|to|till|se|aur|से|और)\s*"
    r"(?P<last>\d{1,2})(:(?P<last_minutes>[0-5]\d))?\s*(?P<last_half>am|pm)?(?![\d:/])"
    # Not "10 to 15 minutes", "2 to 5 January" or "3 to 4 days".
    r"(?!\s*(min|hour|hr|ghant|din|day|week|haft|month|tareekh|tarikh|people|log|st|nd|rd|th"
    r"|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|मिनट|घंट|दिन|हफ़्त|हफ्त|तारीख|जनवरी|फ))",
    re.IGNORECASE,
)
_AT_HOUR = re.compile(
    r"\bat\s+(?P<first>\d{1,2})(:(?P<minutes>[0-5]\d))?\s*(?P<half>am|pm)?(?![\w:])", re.IGNORECASE
)

# "I'll be a bit late", "10 minute late hoon", "thodi der ho jayegi". Not "too late" or "later".
_LATE = re.compile(
    r"\b(be|am|i'm|i’m|running|bit|little|min|mins|minutes?|thod[aie])\s+late\b"
    r"|\blate\s+(ho|hoo?n|hun|aa|pahunch)|\bder\s+(ho|se\s+(aa|join))|देर\s+(हो|से\s+(आ|जॉइन))"
    r"|लेट\s+(हो|हूँ|हूं|आ)",
    re.IGNORECASE,
)
# "6 baje ke baad", "after 6 pm".
_AFTER_HOUR = re.compile(
    r"(?<!\d)(?P<first>\d{1,2})(:(?P<minutes>[0-5]\d))?\s*(baje|बजे)\s+(ke\s+baad|के\s+बाद)"
    r"|\bafter\s+(?P<hour>\d{1,2})(:(?P<past>[0-5]\d))?\s*(?P<half>am|pm)?(?![\w:])"
    r"(?!\s*(min|hour|day|week|month))",
    re.IGNORECASE,
)

# "The first week of January", "January ke pehle hafte". The AI takes these for this week.
_WHICH_WEEK = {
    1: "first|1st|pehle|pahle|पहले",
    2: "second|2nd|doosre|dusre|दूसरे",
    3: "third|3rd|teesre|tisre|तीसरे",
    4: "fourth|4th|chauthe|चौथे",
    5: "last|aakhri|akhri|आख़िरी|आखिरी",
}
_MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
_MONTHS_HINDI = "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split()
_WEEKS = "|".join(_WHICH_WEEK.values())
_WEEK_OF_MONTH = re.compile(
    rf"(?P<week>{_WEEKS})\s+week\s+(of|in)\s+(?P<month>\w+)"
    rf"|(?P<month_first>\S+)\s+(ke|के)\s+(?P<week_last>{_WEEKS})\s+(week|haft[ae]|हफ़्ते|हफ्ते)",
    re.IGNORECASE,
)
# "Subah baat karna pasand hai" says what someone likes, and asks for nothing.
LIKING = re.compile(
    r"(pasand|पसंद)\s+(hai|है)\W*$|^\w+\s+(prefers|likes|loves)\s+[\w\s]+\W*$", re.IGNORECASE
)
# About what was said before, and not about a call that is still to come.
LAST_TIME = re.compile(
    r"\blast\s+(message|note|time|talk\w*|spoke|speak|chat\w*)|(pichh?li|aakhri)\s+baar|पिछली\s+बार",
    re.IGNORECASE,
)
TODAY_OR_SOON = NEAR_DAYS["today"] | {"now", "abhi", "this", "later", "day", "soon"}


def hours_between(said: str, part: Part) -> tuple[time, time] | None:
    """The two ends of "4 to 6", where an hour on its own is the one people are awake for."""
    found = _HOURS.search(said)
    if not found:
        return None
    first, last = int(found["first"]), int(found["last"])
    if not (1 <= first <= 23 and 1 <= last <= 23):
        return None
    says = (found["half"] or found["last_half"] or "").lower()
    if first < 12:
        is_later = says == "pm" or (says != "am" and (first <= 8 or part in ("evening", "night")))
        # "10 to 2 pm" starts in the morning.
        if is_later and part != "morning" and not (found["half"] is None and first > last):
            first += 12
    if last <= first and last < 12:
        last += 12
    start = time(first, int(found["minutes"] or 0))
    end = time(last, int(found["last_minutes"] or 0))
    return (start, end) if start < end else None


def hour_said(said: str, part: Part) -> time | None:
    """The hour in "at 6", for when the AI skips it."""
    found = _AT_HOUR.search(said)
    return _clock_of(found["first"], found["minutes"], found["half"], part) if found else None


def hour_said_after(said: str, part: Part) -> time | None:
    """The same for "after 6"."""
    found = _AFTER_HOUR.search(said)
    if not found:
        return None
    hour, minutes = found["first"] or found["hour"], found["minutes"] or found["past"]
    return _clock_of(hour, minutes, found["half"], part)


def _clock_of(digits: str, minutes: str | None, half: str | None, part: Part) -> time | None:
    if not 1 <= (hour := int(digits)) <= 23:
        return None
    says = (half or "").lower()
    is_later = says == "pm" or (not says and (hour <= 8 or part in ("evening", "night")))
    if hour < 12 and is_later and part != "morning":
        hour += 12
    return time(0 if hour == 12 and says == "am" else hour, int(minutes or 0))


def week_of_month(said: str, today: date) -> tuple[date, date] | None:
    """The first and last day that are still ahead."""
    found = _WEEK_OF_MONTH.search(said)
    if not found:
        return None
    name = (found["month"] or found["month_first"]).casefold()
    week = (found["week"] or found["week_last"]).casefold()
    if name in _MONTHS_HINDI:
        month = _MONTHS_HINDI.index(name) + 1
    elif name[:3] in _MONTHS:
        month = _MONTHS.index(name[:3]) + 1
    else:
        return None
    number = next(n for n, words in _WHICH_WEEK.items() if week in words.split("|"))
    for year in (today.year, today.year + 1):
        next_month = date(year + month // 12, month % 12 + 1, 1)
        end = next_month - timedelta(days=1)
        first = end - timedelta(days=6) if number == 5 else date(year, month, 7 * number - 6)
        last = first + timedelta(days=6)
        if last >= today:
            is_near = first <= today + timedelta(days=MAX_DAYS_AHEAD)
            return (max(first, today), last) if is_near else None
    return None


def days_ruled_out(said: str) -> tuple[Day, ...]:
    found = " ".join(m["after"] or m["before"] for m in _NOT_DAYS.finditer(said))
    return tuple(dict.fromkeys(days_in(found)))


def days_in(text: str) -> list[Day]:
    return [_DAY_OF[word.casefold()] for word in re.findall(_DAY, text, re.IGNORECASE)]


def is_late(said: str) -> bool:
    return _LATE.search(said) is not None


def is_again_and_again(said: str) -> bool:
    return _AGAIN_AND_AGAIN.search(said) is not None


def without_words(said: str, words: str | None) -> str:
    """What they said to the agent, without the words that are for someone or something else."""
    return said.replace(words, " ") if words else said


def second_person(asked: str, first: Person | None, people: list[Person]) -> tuple[str, str] | None:
    """Someone else they asked for as well, as in "Dadi tomorrow and Riya on Sunday", and what they
    said before that name. Someone they only talk about, as in "about Dadi's birthday", is not."""
    if first is None:
        return None
    for person in people:
        name = re.escape(person.nickname)
        found = re.search(rf"{_AND}\s*(?:with\s+|to\s+)?{name}(?![\w'’])", asked, re.IGNORECASE)
        if found and person.nickname.casefold() != first.nickname.casefold():
            return person.nickname, asked[: found.start()]
    return None


def split_words(text: str) -> set[str]:
    # Split at spaces and punctuation. "\w" would break Hindi words at their vowel signs.
    return set(re.split(r"[\s.,!?;:'\"“”‘’()।…-]+", text.casefold())) - {""}
