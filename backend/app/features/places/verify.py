"""What of the agent's answer we believe: only what the search results it came with say.

The agent reads web pages, and an AI can make things up or do what a page tells it to. So a place
is kept only if its name stands in a result, and a fact only if its quote stands in a result that
names that place: word for word, spaces and capitals aside. Everything else is dropped. Nothing
here reads a page or calls anyone.
"""

import hashlib
import re
import unicodedata
from collections import defaultdict
from typing import NamedTuple, get_args
from urllib.parse import urlsplit

from .hours import read_hours
from .models import Kind, Place
from .price import read_price

MOST_PLACES = 8
_LONGEST_NAME = 80
_LONGEST_QUOTE = 160
_LONGEST_ID = 80

# For each thing a quote can show: the field the agent puts it in, and words that say it. A quote
# that stands in a result but says something else counts for nothing.
_SAYS = {
    "veg": ("veg_quote", r"(?:pure[- ]?)?veg|vegetarian|vegan|shakahari|शाकाहारी"),
    "jain": ("jain_quote", r"jain|जैन"),
    "halal": ("halal_quote", r"halal|हलाल"),
    "step_free": (
        "step_free_quote",
        r"wheelchairs?(?:-\w+)?|ramps?|lifts?|step[- ]free|(?:no|without) (?:steps|stairs)",
    ),
    "seating": ("seating_quote", r"seats?|seating|benches|bench|sit"),
    "quiet": ("quiet_quote", r"quiet|calm|peaceful|serene|tranquil"),
    "outdoors": (
        "outdoors_quote",
        r"outdoors?(?:[- ]\w+)?|open[- ]air|gardens?|lawns?|terrace|courtyard|outside",
    ),
}
_NEEDS = ("veg", "jain", "halal", "step_free", "seating")
_MOODS = ("quiet", "outdoors")
# Words that turn a claim round, or leave it in doubt. A wrong "yes" could leave someone on a
# staircase, so any of them near the words throws the quote away.
_NOT = frozenset(
    "no not never without isn't aren't don't doesn't cannot can't lacks lacking limited partial"
    " partially difficult unavailable nor".split()
)
_LOOKS_BACK = 4
# How far after a place's name, on a page about many, words can still be about that place.
_NEAR_LETTERS = 300
# Where a list goes on to its next place: a new line with a heading, a bullet or a number.
_NEXT_ITEM = re.compile(r"\n\s*(?:#|[-*•]\s|\d+[.)]\s)")
# These say "no" and mean yes.
_NO_STEPS = re.compile(r"\b(?:no (?:steps|stairs)|without (?:steps|stairs))\b")
_NON_VEG = re.compile(r"\bnon[- ]?veg(?:etarian)?\b|नॉन[- ]वेज")


class _Result(NamedTuple):
    url: str
    # Empty when it only repeats what was searched for.
    title: str
    # Its title and each extract by itself, so that no quote runs from one into the next.
    texts: tuple[str, ...]


class _Stand(NamedTuple):
    """Where a quote stands: the sentence before it, and what comes right after."""

    before: str
    after: str


def places_from(answer: dict, city: str, not_in: tuple[str, ...] = ()) -> list[Place]:
    """The places in one answer that we can stand behind, with only the facts we can. None of them
    is in an area of `not_in`, also when only the agent says that it is."""
    results = _results(answer)
    listed = _listed(answer)
    areas_named = defaultdict(set)
    for item in listed:
        areas_named[_plain(item["name"])].add(_plain(item.get("area")).split(",")[0])

    found: dict[str, Place] = {}
    for item in listed:
        name = _plain(item["name"])
        naming = [r for r in results if any(_stands(name, text) for text in r.texts)]
        # Two branches of one chain: a fact must come from a result about this one.
        if len(areas_named[name]) > 1:
            branch = _plain(item.get("area")).split(",")[0]
            naming = [r for r in naming if any(_stands(branch, text) for text in r.texts)]
        link = item.get("source_url")
        if not naming or item.get("kind") not in get_args(Kind):
            continue
        if not _is_web_link(link) or link not in {r.url for r in results}:
            continue
        place = _place(item, city, link, naming)
        where = f"{place.name}, {place.area}, {_tidy(item.get('area'))}"
        if any(_stands(_plain(area), where) for area in not_in):
            continue
        found.setdefault(place.id, place)
    return list(found.values())[:MOST_PLACES]


def _place(item: dict, city: str, link: str, naming: list[_Result]) -> Place:
    name = _tidy(item["name"])
    # The parts of the area that a result about this place says, and otherwise only the city.
    area = ", ".join(
        part.strip()
        for part in _tidy(item.get("area"))[:_LONGEST_NAME].split(",")
        if any(_stands(_plain(part), text) for r in naming for text in r.texts)
    )
    needs = {need: "yes" for need in _NEEDS if _says(item, need, naming)}
    hours_said = _quoted(item, "hours_quote", naming)
    hours = read_hours(hours_said) if hours_said else None
    price_said = _quoted(item, "price_quote", naming)
    return Place(
        id=_slug(name, area or city),
        name=name,
        city=city,
        area=area or city,
        kind=item["kind"],
        source_url=link,
        moods=tuple(mood for mood in _MOODS if _says(item, mood, naming)),
        price=read_price(price_said) if price_said else None,
        hours=hours,
        hours_listed=hours_said if hours else None,
        **needs,
    )


def _results(answer: dict) -> list[_Result]:
    """What the web search gave back, which is all that code trusts."""
    found = []
    for message in _dicts(answer.get("output")):
        for part in _dicts(message.get("parts")):
            if part.get("type") != "dynamic-tool" or part.get("toolName") != "web_search":
                continue
            asked = _plain((part.get("input") or {}).get("query"))
            for result in _dicts((part.get("output") or {}).get("results")):
                title = result.get("title")
                highlights = result.get("highlights")
                # Some search pages are titled with the agent's own query, which proves nothing.
                title = title if isinstance(title, str) and _plain(title) != asked else ""
                texts = [title] if title else []
                texts += highlights if isinstance(highlights, list) else []
                url = result.get("url")
                if isinstance(url, str):
                    texts = tuple(text for text in texts if isinstance(text, str))
                    found.append(_Result(url, title, texts))
    return found


def _listed(answer: dict) -> list[dict]:
    """The places the agent wrote down that have a name we can use."""
    wrote = answer.get("structuredOutput")
    items = _dicts(wrote.get("places") if isinstance(wrote, dict) else None)
    return [item for item in items if _is_a_name(item.get("name"))]


def _is_a_name(name: object) -> bool:
    if not isinstance(name, str) or not 3 <= len(_tidy(name)) <= _LONGEST_NAME:
        return False
    if any(unicodedata.category(c) == "Cc" for c in name) or re.search(r"://|www\.|[<>]", name):
        return False
    return any(unicodedata.category(c)[0] == "L" for c in name)


def _is_web_link(link: object) -> bool:
    if not isinstance(link, str) or any(c.isspace() for c in link):
        return False
    try:
        parts = urlsplit(link)
    except ValueError:
        return False
    # "name@host" is a way to make a link look like it goes somewhere else.
    return parts.scheme == "https" and bool(parts.hostname) and "@" not in parts.netloc


def _quoted(item: dict, field: str, naming: list[_Result]) -> str | None:
    """The quote, if it stands in a result that names the place."""
    quote = _tidy(item.get(field))
    if not quote or len(quote) > _LONGEST_QUOTE:
        return None
    return quote if any(_stands(_plain(quote), t) for r in naming for t in r.texts) else None


def _says(item: dict, thing: str, naming: list[_Result]) -> bool:
    """Whether the quote for this stands, says it, and nothing round it takes it back."""
    field, words = _SAYS[thing]
    quote = _quoted(item, field, naming)
    if not quote:
        return False
    said = _plain(quote)
    if thing == "veg":
        said = _NON_VEG.sub(" ", said)
    if not re.search(rf"(?<![\w-])(?:{words})(?![\w])", said):
        return False
    if thing in _NEEDS and not any(_is_about(item["name"], quote, r) for r in naming):
        return False
    return any(
        _is_plain_yes(stand, _plain(quote))
        for r in naming
        for text in r.texts
        for stand in _stands(_plain(quote), text)
    )


def _is_about(name: str, quote: str, result: _Result) -> bool:
    """Whether these words are about this place. On a page that lists many places, one's ramp must
    not be taken for another's: someone would find stairs."""
    if _stands(_plain(name), result.title):
        return any(_stands(_plain(quote), text) for text in result.texts)
    pattern = _loosely(name) + rf"(?P<between>.{{0,{_NEAR_LETTERS}}}?)" + _loosely(quote)
    return any(
        not _NEXT_ITEM.search(match["between"])
        for text in result.texts
        for match in re.finditer(pattern, _same_letters(text), re.DOTALL)
    )


def _is_plain_yes(stand: _Stand, quote: str) -> bool:
    before = re.findall(r"[\w'-]+", stand.before)[-_LOOKS_BACK:]
    said = _NO_STEPS.sub(" ", " ".join([*before, quote]))
    if _NOT & set(re.findall(r"[\w'-]+", said)) or "नहीं" in said:
        return False
    # "Wheelchair access? No", "wheelchair access: no" and "a ramp is not there".
    return not re.match(r" ?(?:\?|[:\-–|] ?no\b|(?:is|are) (?:not|un)|नहीं)", stand.after)


def _stands(needle: str, text: str) -> list[_Stand]:
    """Each place `needle`, already plain, stands in `text` as whole words."""
    if not needle:
        return []
    text = _same_letters(text)
    pattern = _loosely(needle)
    found = []
    for match in re.finditer(pattern, text):
        start, end = match.span()
        cut_at_start = start > 0 and _is_word(text[start - 1]) and _is_word(needle[0])
        cut_at_end = end < len(text) and _is_word(text[end]) and _is_word(needle[-1])
        if not cut_at_start and not cut_at_end:
            sentence = re.split(r"[.!?;|\n]", text[:start])[-1]
            found.append(_Stand(sentence, " ".join(text[end : end + 12].split())))
    return found


def _loosely(words: str) -> str:
    """A pattern in which any run of spaces or line breaks in the page matches one space of ours."""
    return r"\s+".join(map(re.escape, _plain(words).split()))


def _same_letters(text: str) -> str:
    """Capitals aside, with its line breaks kept."""
    return unicodedata.normalize("NFC", text).casefold().replace("’", "'")


def _is_word(letter: str) -> bool:
    # Marks too, as Hindi vowel signs are part of a word.
    return unicodedata.category(letter)[0] in "LMN"


def _plain(text: object) -> str:
    """Spaces and capitals aside."""
    if not isinstance(text, str):
        return ""
    return " ".join(unicodedata.normalize("NFC", text).casefold().replace("’", "'").split())


def _tidy(text: object) -> str:
    return " ".join(text.split()) if isinstance(text, str) else ""


def _dicts(value: object) -> list[dict]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _slug(name: str, area: str) -> str:
    text = unicodedata.normalize("NFC", f"{name} {area}").casefold()
    slug = "-".join("".join(c if _is_word(c) else " " for c in text).split())
    if len(slug) <= _LONGEST_ID:
        return slug
    # Cut short, two branches could come out the same, so a mark of the whole is added.
    return f"{slug[: _LONGEST_ID - 9]}-{hashlib.sha256(slug.encode()).hexdigest()[:8]}"
