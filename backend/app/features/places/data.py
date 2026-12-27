"""The list of places, kept as a file in the repository so that every change is reviewed.

One fact is one line, always in the same order, so a check shows up as a few changed lines.
"""

import json
import os
from datetime import date
from pathlib import Path

from .hours import read_stretch, write_stretch
from .models import FACTS, WEEKDAYS, Hours, Place, Provenance

DATA = Path(__file__).with_name("data") / "bengaluru.json"
CREDIT = (
    "Contains information from OpenStreetMap, available under the Open Database Licence: "
    "https://www.openstreetmap.org/copyright"
)
ODBL = "ODbL-1.0"
# A venue's or tourism office's own page: we keep the fact and the link, never its text.
OFFICIAL = "official page: fact and link only"

_FIVE = ("value", "source_url", "source_licence", "checked_on", "checked_by")
_LISTS = ("moods", "festivals")


def load(path: Path = DATA) -> list[Place]:
    """Raises on anything that isn't as expected, rather than guessing what was meant."""
    saved = json.loads(path.read_text(encoding="utf-8"))
    places = [_place(row) for row in saved["places"]]
    if len({p.id for p in places}) != len(places):
        raise ValueError("two places have the same id")
    return places


def save(places: list[Place], path: Path = DATA) -> None:
    rows = ",\n".join(_written(place) for place in places)
    text = f'{{\n  "credit": {_json(CREDIT)},\n  "places": [\n{rows}\n  ]\n}}\n'
    # Written beside and then moved, so that stopping halfway never leaves half a list.
    partial = path.with_name(path.name + ".partial")
    partial.write_text(text, encoding="utf-8")
    os.replace(partial, path)


def _place(row: dict) -> Place:
    extra = set(row) - {"id", *FACTS}
    if extra:
        raise ValueError(f"{row.get('id')} has fields we don't know: {sorted(extra)}")
    values, sources = {}, {}
    for name in FACTS:
        if name not in row:
            continue
        fact = row[name]
        if set(fact) != set(_FIVE):
            raise ValueError(f"{row['id']}: {name} needs exactly {', '.join(_FIVE)}")
        value = fact["value"]
        if name == "hours":
            value = _hours(value)
        elif name in _LISTS:
            value = tuple(value)
        values[name] = value
        checked_on = fact["checked_on"]
        sources[name] = Provenance(
            fact["source_url"],
            fact["source_licence"],
            date.fromisoformat(checked_on) if checked_on else None,
            fact["checked_by"],
        )
    return Place(id=row["id"], sources=sources, **values)


def _written(place: Place) -> str:
    lines = [f'      "id": {_json(place.id)}']
    for name in FACTS:
        source = place.sources.get(name)
        if source is None or not place.knows(name):
            continue
        value = getattr(place, name)
        if name == "hours":
            # A day we don't know is left out.
            value = {
                day: [write_stretch(s) for s in stretches]
                for day, stretches in zip(WEEKDAYS, value, strict=True)
                if stretches is not None
            }
        five = (
            value,
            source.source_url,
            source.source_licence,
            source.checked_on.isoformat() if source.checked_on else None,
            source.checked_by,
        )
        lines.append(f'      "{name}": {_json(dict(zip(_FIVE, five, strict=True)))}')
    return "    {\n" + ",\n".join(lines) + "\n    }"


def _hours(saved: dict) -> Hours:
    if set(saved) - set(WEEKDAYS):
        raise ValueError(f"hours have days we don't know: {sorted(saved)}")
    return tuple(tuple(map(read_stretch, saved[day])) if day in saved else None for day in WEEKDAYS)


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False)
