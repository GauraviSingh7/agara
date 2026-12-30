"""How often something comes back, from the words themselves, and when it does next."""

import re
from calendar import monthrange
from datetime import date, datetime, timedelta, tzinfo
from typing import Literal, get_args

from .plain_words import MONTHS, MONTHS_HINDI, days_in, is_again_and_again, is_only_a_time
from .twins import in_hindi

Repeats = Literal["daily", "weekdays", "weekly", "monthly", "yearly"]
REPEATS: tuple[Repeats, ...] = get_args(Repeats)

_EVERY = r"(?:\b(?:every|each|har)|(?<!\S)हर)\s+"
_OFTEN: dict[Repeats, re.Pattern] = {
    "weekdays": re.compile(rf"{_EVERY}(?:weekday|working\s+day)", re.IGNORECASE),
    "yearly": re.compile(rf"\byearly\b|{_EVERY}(?:year|saal|साल)", re.IGNORECASE),
    "monthly": re.compile(rf"\bmonthly\b|{_EVERY}(?:month|mahin|महीन)", re.IGNORECASE),
    "daily": re.compile(
        r"\b(?:daily|everyday|roz|rozana)\b|(?<!\S)(?:रोज़|रोज|प्रतिदिन)(?!\S)"
        rf"|{_EVERY}(?:single\s+)?(?:day\b|morning|afternoon|evening|night|din\b|subah|dopahar"
        r"|shaam|raat|दिन|सुबह|दोपहर|शाम|रात|रोज)",
        re.IGNORECASE,
    ),
    "weekly": re.compile(
        rf"\bweekly\b|{_EVERY}(?:week\b|haft|हफ़्त|हफ्त|\w+day\b|\w+(?:vaar|var|waar|war)\b"
        r"|\S+वार|\S+डे(?!\S))",
        re.IGNORECASE,
    ),
}
_OTHER = re.compile(rf"{_EVERY}(?:other|second|alternate|doosr|dusr|दूसर)", re.IGNORECASE)
_DAY_OF_MONTH = re.compile(
    r"(?<!\d)(?P<day>\d{1,2})\s*(?:st|nd|rd|th|tareekh|tarikh|तारीख|तारीख़)(?!\w)"
    r"|\bon\s+(?:the\s+)?(?P<on>\d{1,2})(?![\w:])",
    re.IGNORECASE,
)
_WHEN_FIRST = re.compile(
    r"^(?:(?:every|each|har|हर)\s+\S+|daily|roz|रोज़|रोज|(?:in\s+the\s+)?(?:morning|evening|afternoon)"
    r"|(?:kal|aaj|parso|कल|आज|परसों|tomorrow|today)(?=\s+(?:subah|dopahar|shaam|raat|सुबह|दोपहर|शाम|रात|\d))"
    r"|subah|dopahar|shaam|raat|सुबह|दोपहर|शाम|रात|(?:at\s+)?\d{1,2}(?::\d\d)?\s*(?:am|pm|baje|बजे)"
    r"|(?:ki\s+|की\s+)?\d{1,2}\s*(?:tareekh|tarikh|तारीख)|ko|को|mein|में"
    r"|ਹਰ\s+\S+|ਰੋ(?:ਜ਼|ਜ਼?)|(?:ਕੱਲ੍ਹ|ਅੱਜ|ਪਰਸੋਂ)(?=\s+(?:ਸਵੇਰੇ|ਦੁਪਹਿਰ|(?:ਸ਼|ਸ਼?)ਾਮ|ਰਾਤ|\d))|ਸਵੇਰੇ|ਦੁਪਹਿਰੇ?|(?:ਸ਼|ਸ਼?)ਾਮ(?:ੀਂ)?"
    r"|ਰਾਤ(?:ੀਂ)?|\d{1,2}(?::\d\d)?\s*ਵਜੇ|ਨੂੰ|ਵਿੱਚ"
    r"|(?:दर|प्रत्येक)\s+\S+|दररोज|(?:उद्या|परवा)(?=\s+(?:सकाळी|दुपारी|संध्याकाळी|रात्री|\d))"
    r"|सकाळी|दुपारी|संध्याकाळी|रात्री|\d{1,2}(?::\d\d)?\s*वाजता)\s+(?=\S)",
    re.IGNORECASE,
)
# Those that `_WHEN_FIRST` does not know.
_LATER_ALPHABETS = re.compile("[\\d\\s]*[\u0980-\u09ff\u0a80-\u0dff]")
_BIRTHDAY = re.compile(
    r"\b(birthday|bday|anniversary|janamdin|janmdin)\b|जन्मदिन|सालगिरह", re.IGNORECASE
)
_MONTH = "|".join([*(rf"{name}[a-z]*" for name in MONTHS), *MONTHS_HINDI, "फरवरी"])
_DATE = re.compile(
    rf"(?<!\d)(?P<day>\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?(?P<month>{_MONTH})"
    rf"|\b(?P<month_first>{_MONTH})\s+(?P<day_last>\d{{1,2}})(?!\d)",
    re.IGNORECASE,
)


def repeats_said(said: str) -> Repeats | None:
    """None when it is once, or oftener than this can do: "every other day", "every Sunday and
    Wednesday". The person is told so."""
    said = in_hindi(said)
    if not (is_again_and_again(said) or _OFTEN["yearly"].search(said)) or _OTHER.search(said):
        return None
    if len(set(days_in(said))) > 1:
        return None
    return next((often for often, words in _OFTEN.items() if words.search(said)), None)


def first_day_of(said: str, repeats: Repeats | None, today: date) -> date | None:
    """The next 5th, for "every month on the 5th"."""
    found = _DAY_OF_MONTH.search(in_hindi(said)) if repeats == "monthly" else None
    if not found or not 1 <= (day := int(found["day"] or found["on"])) <= 31:
        return None
    coming = today.replace(day=min(day, monthrange(today.year, today.month)[1]))
    return coming if coming > today else _step(today, "monthly", day)


def _is_when(words: list[str]) -> bool:
    said = " ".join(words)
    return is_only_a_time(said) or re.fullmatch(r"रोज|हर \S+", in_hindi(said).strip()) is not None


def without_when(what: str) -> str:
    """ "Water the plants" of "every evening at 6 water the plants". The card shows when."""
    while (rest := _WHEN_FIRST.sub("", what)) and rest != what:
        what = rest
    if not _LATER_ALPHABETS.match(what):
        return what
    # The other languages are read word by word, each with its Hindi twin.
    words = what.split()
    while len(words) > 1:
        length = next((n for n in (3, 2, 1) if n < len(words) and _is_when(words[:n])), 0)
        if not length:
            break
        words = words[length:]
    return " ".join(words)
    return what


def next_time(at: datetime, repeats: Repeats, zone: tzinfo, after: datetime) -> datetime:
    """The first time after `after`, at the same hour on their clock."""
    first = at.astimezone(zone)
    day, clock = first.date(), first.time()
    while True:
        day = _step(day, repeats, first.day)
        coming = datetime.combine(day, clock, zone)
        if coming > after:
            return coming


def _step(day: date, repeats: Repeats, day_of_month: int) -> date:
    match repeats:
        case "daily":
            return day + timedelta(days=1)
        case "weekdays":
            return day + timedelta(days={4: 3, 5: 2}.get(day.weekday(), 1))
        case "weekly":
            return day + timedelta(days=7)
        case "monthly":
            year, month = day.year + day.month // 12, day.month % 12 + 1
        case "yearly":
            year, month = day.year + 1, day.month
    # The 31st is the last day where there is none.
    return date(year, month, min(day_of_month, monthrange(year, month)[1]))


def birthday_in(said: str, today: date) -> date | None:
    """The next one, if they say which day of the year it is."""
    said = in_hindi(said)
    found = _DATE.search(said) if _BIRTHDAY.search(said) else None
    if not found:
        return None
    name = (found["month"] or found["month_first"]).casefold()
    names = [*MONTHS_HINDI]
    if name == "फरवरी":
        month = 2
    else:
        month = names.index(name) + 1 if name in names else MONTHS.index(name[:3]) + 1
    day = int(found["day"] or found["day_last"])
    for year in (today.year, today.year + 1):
        if 1 <= day <= monthrange(2028, month)[1]:  # a leap year has every date
            coming = date(year, month, min(day, monthrange(year, month)[1]))
            if coming > today:
                return coming
    return None
