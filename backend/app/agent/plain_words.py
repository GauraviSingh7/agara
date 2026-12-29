"""What can be told from the words themselves, where the AI often gets it wrong.

More fields in the AI's form made it worse at the ones it had, so these are looked for in code.
They know English, and Hindi, Punjabi and Marathi in both scripts. For other languages the AI's
own answer stands.
"""

import re
from datetime import date, time, timedelta

from app.voice.context import Person

from .names import MORE, any_of, names_in
from .times import Day, Part
from .twins import in_hindi

MAX_DAYS_AHEAD = 60
PRONOUNS = {"her", "him", "them", "usse", "unse", "use", "unko", "usko"}
PRONOUNS |= {"उससे", "उनसे", "उसे", "उन्हें", "उनको", "उसको"}
PRONOUNS |= {"तिला", "त्याला", "त्यांना", "तिच्याशी", "त्याच्याशी", "त्यांच्याशी"}
PRONOUNS |= {"ਉਸ", "ਉਸਨੂੰ", "ਉਸ ਨੂੰ", "ਉਹਨੂੰ", "ਉਸ ਨਾਲ", "ਉਹਨਾਂ", "ਉਨ੍ਹਾਂ", "ਉਨ੍ਹਾਂ ਨੂੰ", "ਉਨ੍ਹਾਂ ਨਾਲ"}
# The AI mixes up "kal" and "parso" now and then, so these words are settled in code.
NEAR_DAYS: dict[Day, set[str]] = {
    "today": {"today", "tonight", "aaj", "आज", "टुडे"},
    "tomorrow": {"tomorrow", "kal", "कल", "टुमॉरो", "टुमारो"},
    "day_after_tomorrow": {"parso", "parson", "परसों"},
}
WEEKDAY_WORDS: dict[Day, set[str]] = {
    "monday": {"monday", "somvaar", "somvar", "somwar", "सोमवार", "मंडे"},
    "tuesday": {"tuesday", "mangalvaar", "mangalvar", "mangalwar", "मंगलवार", "ट्यूजडे", "ट्यूज़डे"},
    "wednesday": {"wednesday", "budhvaar", "budhvar", "budhwar", "बुधवार", "वेडनेसडे"},
    "thursday": {"thursday", "guruvaar", "guruvar", "guruwar", "गुरुवार", "थर्सडे"},
    "friday": {"friday", "shukravaar", "shukravar", "shukrawar", "शुक्रवार", "फ्राइडे", "फ़्राइडे"},
    "saturday": {"saturday", "shanivaar", "shanivar", "shaniwar", "शनिवार", "सैटरडे"},
    "sunday": {"sunday", "ravivaar", "ravivar", "raviwar", "itvaar", "itvar", "itwar"}
    | {"रविवार", "इतवार", "संडे"},
}
_DAY_OF = {
    word: day
    for day, words in (NEAR_DAYS | WEEKDAY_WORDS | {"weekend": {"weekend", "वीकेंड"}}).items()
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
_PARTS: dict[Part, set[str]] = {
    "morning": {"morning", "subah", "सुबह"},
    "afternoon": {"afternoon", "dopahar", "दोपहर"},
    "evening": {"evening", "shaam", "sham", "शाम"},
    "night": {"night", "tonight", "raat", "रात"},
}
# When most families are done with it, and when they are not at it yet.
_MEALS = {
    "breakfast|nashta|nashte|नाश्ता|नाश्ते": (time(8), time(9)),
    "lunch|dopahar ke khane|लंच": (time(12, 30), time(14)),
    "work|office|kaam|ऑफ़िस|ऑफिस|काम": (time(9), time(18, 30)),
    "tea|chai|चाय": (time(16), time(17)),
    "dinner|raat ke khane|डिनर": (time(19, 30), time(20, 30)),
}
_MEAL = "|".join(_MEALS)
_AFTER_MEAL = re.compile(
    rf"\bafter\s+(?:my\s+|the\s+)?({_MEAL})\b|(?<!\w)({_MEAL})\s+(?:ke|के)\s+(?:baad|बाद)",
    re.IGNORECASE,
)
_BEFORE_MEAL = re.compile(
    rf"\bbefore\s+(?:my\s+|the\s+)?({_MEAL})\b|(?<!\w)({_MEAL})\s+(?:se|से)\s+(?:pehle|पहले)",
    re.IGNORECASE,
)
_OR = r"\b(or|and|ya|aur)\b|या|और"
_NAMES_OF_MONTHS = (
    "january|february|march|april|may|june|july|august|september|october|november|december"
    "|जनवरी|फ़रवरी|मार्च|अप्रैल|मई|जून|जुलाई|अगस्त|सितंबर|अक्टूबर|नवंबर|दिसंबर"
)
_WHOLE_MONTH = re.compile(
    r"(?P<next>\bnext\s+month\b|\bagle\s+mahine\b|अगले\s+महीने)"
    r"|(?P<this>\b(?:this|the)\s+month\b|\bis\s+mahine\b|इस\s+महीने|\bmahine\s+ke\s+(?:end|aakhir)\b)"
    rf"|\b(?:in|during|of|by)\s+(?:early\s+|late\s+)?(?P<name>{_NAMES_OF_MONTHS})\b(?!\s+\d)"
    rf"|(?<!\d\s)(?P<name_first>(?<!\w)(?:{_NAMES_OF_MONTHS}))\s+(?:mein|में|ke|के)(?!\w)",
    re.IGNORECASE,
)
_BEGINNING = re.compile(r"\b(beginning|start|early|shuru)\b|शुरू", re.IGNORECASE)
_END = re.compile(r"\b(end|late|aakhir|akhir)\b|आख़िर|आखिर|अंत", re.IGNORECASE)
_AND = r"(?:\band\b|\baur\b|(?<!\S)और(?!\S)|&)"
# "Every Sunday", "daily", "har roz". Only one call or reminder is ever set up at a time.
_AGAIN_AND_AGAIN = re.compile(
    r"\b(daily|everyday|weekly|monthly|roz|rozana)\b|(?<!\S)(रोज़|रोज|प्रतिदिन)(?!\S)"
    r"|(\b(every|each|har)|(?<!\S)हर)\s+(other\s+)?"
    r"(\w*day|week|weekend|month|morning|afternoon|evening|night|din|haft[ae]|mahin[ae]|subah"
    r"|shaam|raat|\w*vaar\b|दिन|हफ़्त|हफ्त|महीन|सुबह|शाम|रात|सोम|मंगल|बुध|गुरु|शुक्र|शनि|रवि|इतवार|\S+डे(?!\S))",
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
    r"\bat\s+(?P<first>\d{1,2})(:(?P<minutes>[0-5]\d))?\s*(?P<half>am|pm)?(?![\w:])"
    # "To 9 am", and "9 baje" but not "9 baje ke baad".
    r"|\b(?:to|by)\s+(?P<to>\d{1,2})(:(?P<to_minutes>[0-5]\d))?\s*(?P<to_half>am|pm)\b"
    r"|(?<!\d)(?P<baje>\d{1,2})(:(?P<baje_minutes>[0-5]\d))?\s*(?:baje|बजे)"
    r"(?!\s*(?:ke|के|se|से)\s+(?:baad|bad|pehle|बाद|पहले))",
    re.IGNORECASE,
)

_VERB = r"(?:tell|ask|call|message|bolo|batao|pucho|poocho)"
_ME = re.compile(r"\b(me|us|myself|mere|mujhe)\s*$", re.IGNORECASE)
_TOGETHER = re.compile(
    r"\b(together|group|conference|same\s+call|ek\s+saath|sab\s+ke\s+saath)\b|एक\s+साथ",
    re.IGNORECASE,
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
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
MONTHS_HINDI = "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split()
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
# Now, in a little while and quickly.
TODAY_OR_SOON |= {"der", "jaldi", "अभी", "देर", "जल्दी"}
# The letters we know these words in. In any other language nobody can tell that "today" is missing.
_KNOWN_LETTERS = re.compile(r"[\x00-\x7f\u0900-\u097f\u0980-\u09ff\u0a00-\u0a7f\u2010-\u2026]*")


def says_no_today(said: str) -> bool:
    """True when nothing they said means today or soon, in a language the rules know."""
    return bool(_KNOWN_LETTERS.fullmatch(said)) and not known_words(said) & TODAY_OR_SOON


def hours_between(said: str, part: Part) -> tuple[time, time] | None:
    """The two ends of "4 to 6", where an hour on its own is the one people are awake for."""
    found = _HOURS.search(in_hindi(said))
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


def part_said(said: str) -> Part:
    """The one part of the day they name, for when the AI skips it."""
    named = {part for part, words in _PARTS.items() if known_words(said) & words}
    return named.pop() if len(named) == 1 else "any"


def around_a_meal(said: str) -> tuple[time | None, time | None]:
    """From when and until when, for "after lunch" and "before dinner"."""
    said = in_hindi(said)
    after, before = _AFTER_MEAL.search(said), _BEFORE_MEAL.search(said)
    return (_meal(after)[1] if after else None, _meal(before)[0] if before else None)


def _meal(found: re.Match) -> tuple[time, time]:
    word = next(group for group in found.groups() if group).casefold()
    return next(hours for words, hours in _MEALS.items() if word in words.split("|"))


def hour_said(said: str, part: Part) -> time | None:
    """The hour in "at 6", for when the AI skips it."""
    found = _AT_HOUR.search(in_hindi(said))
    if not found:
        return None
    hour = found["first"] or found["to"] or found["baje"]
    minutes = found["minutes"] or found["to_minutes"] or found["baje_minutes"]
    return _clock_of(hour, minutes, found["half"] or found["to_half"], part)


def hour_said_after(said: str, part: Part) -> time | None:
    """The same for "after 6"."""
    found = _AFTER_HOUR.search(in_hindi(said))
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
    found = _WEEK_OF_MONTH.search(in_hindi(said))
    if not found:
        return None
    name = (found["month"] or found["month_first"]).casefold()
    week = (found["week"] or found["week_last"]).casefold()
    if name in MONTHS_HINDI:
        month = MONTHS_HINDI.index(name) + 1
    elif name[:3] in MONTHS:
        month = MONTHS.index(name[:3]) + 1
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


def days_ruled_out(said: str, picked: Day = "any") -> tuple[Day, ...]:
    """`picked` is the day the AI found. "Not tomorrow, Monday" wants Monday, and only the AI can
    tell that from "not Monday, Tuesday"."""
    found = []
    for match in _NOT_DAYS.finditer(in_hindi(said)):
        days = days_in(match["after"] or match["before"])
        is_list = re.search(_OR, match[0], re.IGNORECASE)
        if match["after"] and not is_list and len(days) > 1 and days[-1] == picked:
            days = days[:-1]
        found += days
    return tuple(dict.fromkeys(found))


def month_said(said: str, today: date) -> tuple[date, date] | None:
    """The days of "next month" or "in January" that are still ahead, or the beginning or end of
    it. Nothing for "5 January", which is a day."""
    said = in_hindi(said)
    found = _WHOLE_MONTH.search(said)
    if not found:
        return None
    name = (found["name"] or found["name_first"] or "").casefold()
    first = today.replace(day=1)
    if found["next"]:
        first = (first + timedelta(days=32)).replace(day=1)
    elif name:
        month = _month_of(name)
        while first.month != month:
            first = (first + timedelta(days=32)).replace(day=1)
    last = (first + timedelta(days=32)).replace(day=1) - timedelta(days=1)
    if _BEGINNING.search(said):
        last = first + timedelta(days=9)
    elif _END.search(said):
        first = last - timedelta(days=9)
    first = max(first, today)
    is_near = first <= min(last, today + timedelta(days=MAX_DAYS_AHEAD))
    return (first, last) if is_near else None


def _month_of(name: str) -> int:
    return (MONTHS_HINDI.index(name) if name in MONTHS_HINDI else MONTHS.index(name[:3])) + 1


def days_in(text: str) -> list[Day]:
    return [_DAY_OF[word.casefold()] for word in re.findall(_DAY, in_hindi(text), re.I)]


def is_together(said: str) -> bool:
    """They want one call with everyone in it."""
    return _TOGETHER.search(in_hindi(said)) is not None


def is_late(said: str) -> bool:
    return _LATE.search(in_hindi(said)) is not None


def is_again_and_again(said: str) -> bool:
    return _AGAIN_AND_AGAIN.search(in_hindi(said)) is not None


def without_words(said: str, words: str | None) -> str:
    """What they said to the agent, without the words that are for someone or something else."""
    return said.replace(words, " ") if words else said


def words_for_one(
    words: str | None, said: str, first: Person | None, people: list[Person]
) -> str | None:
    """Only what they said for this person: "I reached" in "I reached and Riya that I'm late", and
    nothing for Riya in "tell Dadi happy birthday and ask Riya". Words for one person must never
    reach another."""
    if words is None:
        return None
    forms = names_in(said, people)
    others = any_of({form: person for form, person in forms.items() if person != first})
    if not others:
        return words
    begins = rf"\s*(?:{_AND}|,)\s*(?:also\s+)?(?:{_VERB}\s+)?(?:{others})\s+"
    found = re.search(rf"{begins}(?:that|to\s+say|ko|ki|को|कि)(?![\w\u0900-\u097f])", words, re.I)
    if found:
        words = words[: found.start()].strip()
    if first:
        # Between someone else's name and theirs, it was for someone else.
        before = said[: _first_place(said, first, forms)]
        if words in before and re.search(others, before.split(words)[0], re.IGNORECASE):
            return None
    return words or None


def _first_place(said: str, person: Person, forms: dict[str, Person]) -> int:
    """Where they first name this person, or 0 if they don't."""
    found = re.search(
        any_of({f: p for f, p in forms.items() if p.id == person.id}) or "$^", said, re.I
    )
    return found.start() if found else 0


def others_asked(
    asked: str, first: Person | None, people: list[Person]
) -> list[tuple[Person, str, str]]:
    """The others they asked for, as in "Dadi tomorrow and Riya on Sunday", each with what was said
    before their part, and their part. Someone they only talk about, as in "about Dadi's birthday"
    or "about me and Dadi", is not one of them."""
    if first is None:
        return []
    forms = names_in(asked, people)
    if len({person.id for person in forms.values()}) < 2:
        return []
    names = any_of(forms)
    # Hindi vowel signs are not letters to Python.
    name = rf"(?P<name>{names})(?![{MORE}'’])"
    joined = [
        match
        for match in re.finditer(
            rf"{_AND}\s*(?:(?:with|to|{_VERB})\s+)?{name}", asked, re.IGNORECASE
        )
        if not _ME.search(asked[: match.start()])
    ]
    if not joined:
        return []
    # Dadi, Riya and Nana: the one that begins it, the ones before a comma, and those after "and".
    parts = {match.start(): match["name"] for match in joined}
    listed = rf"(?<!\w){name}(?=\s*(?:,|{_AND})\s*(?:{names})(?![{MORE}]))"
    taken = {match.start("name") for match in joined}
    for match in re.finditer(listed, asked, re.IGNORECASE):
        if match.start() not in taken:
            parts[match.start()] = match["name"]
    begins = re.search(rf"(?<!\w){name}", asked, re.IGNORECASE)
    if begins and begins.start() < min(parts):
        parts[0] = begins["name"]
    elif begins and begins.start() == min(parts):
        parts[0] = parts.pop(begins.start())
    starts = sorted(parts)
    others = {}
    for start, end in zip(starts, [*starts[1:], len(asked)], strict=True):
        person = forms[parts[start].casefold()]
        if person.id != first.id:
            own = re.sub(rf"^\s*{_AND}\s*", "", asked[start:end], flags=re.IGNORECASE)
            others.setdefault(person.id, (person, asked[:start], own))
    return list(others.values())


_ONLY_A_TIME = re.compile(
    r"(?:\s|\d|[:.,]|am\b|pm\b|o'?clock\b|at\b|ko\b|ke\b|baad\b|pehle\b|baje\b|"
    r"aaj\b|kal\b|parso\b|subah\b|dopahar\b|shaam\b|raat\b|today\b|tomorrow\b|tonight\b|"
    r"morning\b|afternoon\b|evening\b|night\b|"
    r"बजे|को|के|बाद|पहले|आज|कल|परसों|सुबह|दोपहर|शाम|रात)+",
    re.IGNORECASE,
)


def is_only_a_time(name: str) -> bool:
    """The AI sometimes takes "5 baje" or "kal shaam" for somebody's name."""
    return _ONLY_A_TIME.fullmatch(in_hindi(name)) is not None


def split_words(text: str) -> set[str]:
    # Split at spaces and punctuation. "\w" would break Hindi words at their vowel signs.
    return set(re.split(r"[\s.,!?;:'\"“”‘’()।…-]+", text.casefold())) - {""}


def known_words(text: str) -> set[str]:
    """For a rule to look words up in. `split_words` keeps the ones they really said."""
    return split_words(in_hindi(text))
