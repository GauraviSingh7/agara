"""Record that a person checked a place.

    uv run python -m app.features.places.check --list
    uv run python -m app.features.places.check <id>

See docs/places.md.
"""

import argparse
import sys
from collections.abc import Callable
from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import get_args
from urllib.parse import urlsplit

from .data import DATA, OFFICIAL, load, save
from .hours import read_week, write_stretch
from .models import APPEAL_MARKS, MOST_MOODS, UNKNOWN, WEEKDAYS, Mood, Place, Provenance
from .rules import REQUIRED, missing, today_in_india, usable

# Official pages already tell us something about these, so there is less left to check.
FIRST = (
    "indian-music-experience",
    "museum-of-art-and-photography",
    "nehru-planetarium",
    "lalbagh",
    "science-gallery",
    "bangalore-international-centre",
    "ranga-shankara",
    "the-caffeine-baar",
)
# Their terms don't let us keep what they say. A map listing is not a check either.
_NOT_A_SOURCE = (
    "district.in",
    "google.",
    "goo.gl",
    "zomato.",
    "swiggy.",
    "luma.com",
    "lu.ma",
    "meetup.com",
    "openstreetmap.org",
)
_SAY = {"still_open": "still open", "step_free": "step-free", "visit_minutes": "visit minutes"}


def _address(text: str) -> str:
    parts = urlsplit(text)
    host = (parts.hostname or "").lower()
    if parts.scheme not in ("http", "https") or "." not in host:
        raise ValueError("write the whole link, starting with https://")
    for banned in _NOT_A_SOURCE:
        # "google." matches google.co.in too, and none of these match a longer word.
        if f".{banned}" in f".{host}" + ("" if banned.endswith(".") else "."):
            raise ValueError("we may not keep facts from there. Ask the place itself")
    return text


def _yes_no(text: str) -> str:
    if text not in ("yes", "no"):
        raise ValueError("answer yes or no")
    return text


def _price(text: str) -> int:
    if text not in ("0", "1", "2", "3"):
        raise ValueError("answer 0, 1, 2 or 3")
    return int(text)


def _moods(text: str) -> tuple:
    moods = tuple(dict.fromkeys(text.replace(",", " ").split()))
    if not set(moods) <= set(get_args(Mood)) or len(moods) > MOST_MOODS:
        raise ValueError(f"up to two of {', '.join(get_args(Mood))}")
    return moods


def _minutes(text: str) -> int:
    if not text.isdigit() or int(text) == 0:
        raise ValueError("write the number of minutes")
    return int(text)


def _appeal(text: str) -> int:
    if not text.isdigit() or int(text) not in APPEAL_MARKS:
        raise ValueError("answer 40, 50 or 60")
    return int(text)


def _names(text: str) -> tuple:
    return tuple(name.strip() for name in text.split(",") if name.strip())


# What is asked, in order. The first four are needed before a place can be suggested.
_QUESTIONS: tuple[tuple[str, str, Callable], ...] = (
    ("still_open", "Is it still open? yes/no", _yes_no),
    ("hours", "Hours, all seven days, e.g. 'mon closed; tue-fri 10-18; sat,sun 11-19'", read_week),
    ("price", "Price each: 0 free, 1 to Rs 300, 2 to Rs 800, 3 more", _price),
    ("step_free", "Can you get in and around without steps? yes/no", _yes_no),
    ("seating", "Are there seats? yes/no", _yes_no),
    ("veg", "Is there good vegetarian food? yes/no", _yes_no),
    ("jain", "Is there Jain food? yes/no", _yes_no),
    ("halal", "Is there halal food? yes/no", _yes_no),
    ("moods", "Up to two of: quiet, lively, outdoors, new", _moods),
    ("visit_minutes", "How long is a visit, in minutes?", _minutes),
    ("appeal", "How widely liked? our own mark: 40, 50 or 60", _appeal),
    ("festivals", "Festivals it suits, with commas", _names),
    ("area", "Neighbourhood", str),
    ("link", "The place's own website", _address),
)


def _shown(place: Place, fact: str) -> str:
    value = getattr(place, fact)
    if not place.knows(fact):
        return "unknown"
    if fact == "hours":
        return "; ".join(
            f"{day} " + ("unknown" if s is None else ", ".join(map(write_stretch, s)) or "closed")
            for day, s in zip(WEEKDAYS, value, strict=True)
        )
    return ", ".join(value) if isinstance(value, tuple) else str(value)


def _ask(ask, say, question: str, read: Callable):
    """Until the answer makes sense."""
    while True:
        try:
            return read(ask(f"{question}\n> ").strip())
        except ValueError as problem:
            say(f"  {problem}")


def check(
    place_id: str,
    ask: Callable[[str], str] = input,
    say: Callable[[str], None] = print,
    path: Path = DATA,
    today: date | None = None,
) -> bool:
    """Ask about one place and write what was checked. False if nothing was."""
    today = today or today_in_india()
    places = load(path)
    place = next((p for p in places if p.id == place_id), None)
    if place is None:
        say(f"There is no place called {place_id}. --list shows them all.")
        return False

    say(f"{place.name}, {place.area}")
    say("Enter: you did not check it. ok: what is shown is right. ?: you tried and can't tell.")

    def person(text):
        if not text or text.casefold() == "import":
            raise ValueError("write your name")
        return text

    def how(text):
        if text.casefold() in ("visit", "phone"):
            return None, f"team check: {text.casefold()}"
        return _address(text), OFFICIAL

    name = _ask(ask, say, "Your name", person)
    url, licence = _ask(ask, say, "How did you check? visit, phone, or the page's link", how)
    source = Provenance(url, licence, today, name)

    changes, sources = {}, dict(place.sources)
    for fact, question, read in _QUESTIONS:

        def answer(text, fact=fact, read=read):
            if not text:
                return None
            if text == "?":
                if fact not in UNKNOWN:
                    raise ValueError("this one can't be left unknown")
                return (UNKNOWN.get(fact),)
            if text.casefold() == "ok":
                if not place.knows(fact):
                    raise ValueError("nothing is listed to agree with")
                return (getattr(place, fact),)
            typed = text if read in (str, _names, _address) else text.casefold()
            return (read(typed),)

        said = _ask(ask, say, f"{question}  [listed: {_shown(place, fact)}]", answer)
        if said is None:
            continue
        changes[fact] = said[0]
        if said[0] == UNKNOWN.get(fact):
            sources.pop(fact, None)
        else:
            sources[fact] = source

    if not changes:
        say("Nothing was checked, so nothing changed.")
        return False
    updated = replace(place, **changes, sources=sources)
    save([updated if p.id == place_id else p for p in places], path)
    say(f"Saved. {_state(updated, today)}")
    return True


def _state(place: Place, today: date) -> str:
    if usable(place, today):
        return "It can now be suggested."
    left = missing(place, today)
    if not left:
        return "It is not open, so it won't be suggested."
    return "Still to check: " + ", ".join(_SAY.get(fact, fact) for fact in left)


def overview(places: list[Place], today: date) -> str:
    """What is left to do, with the eight to check first on top."""
    by_id = {p.id: p for p in places}
    first = [by_id[i] for i in FIRST if i in by_id]
    rest = [p for p in places if p.id not in FIRST]
    ready = sum(1 for p in places if usable(p, today))
    lines = [f"{ready} of {len(places)} places can be suggested."]
    lines.append(f"Each needs: {', '.join(_SAY.get(f, f) for f in REQUIRED)}.")
    for title, group in (("Check these first", first), ("Then these", rest)):
        lines.append(f"\n{title}:")
        lines += [f"  {p.id}: {_state(p, today)}" for p in group]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m app.features.places.check")
    parser.add_argument("id", nargs="?", help="the place to record a check for")
    parser.add_argument("--list", action="store_true", help="what is still to be checked")
    options = parser.parse_args(argv)
    if options.list == bool(options.id):
        parser.error("give a place's id, or --list")
    if options.list:
        print(overview(load(), today_in_india()))
        return
    try:
        if not check(options.id):
            sys.exit(1)
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nStopped. Nothing was changed.")


if __name__ == "__main__":
    main()
