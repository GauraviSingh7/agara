"""Links out. We send people to Google Maps and District, and keep nothing from either."""

from urllib.parse import urlencode

_MAPS = "https://www.google.com/maps/search/"
# Their terms allow a link and nothing more. No tracking words on the end: their robots.txt
# shuts out any address with a question mark.
DISTRICT_WEEKEND = "https://www.district.in/events/events-this-weekend-in-bengaluru"


def maps_link(name: str, area: str | None = None, city: str = "Bengaluru") -> str:
    """A Google Maps search for a named place. It needs no key."""
    query = ", ".join(part for part in (name.strip(), area, city) if part)
    return f"{_MAPS}?{urlencode({'api': 1, 'query': query})}"
