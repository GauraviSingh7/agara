from urllib.parse import parse_qs, urlsplit

import pytest

from app.features.places.links import DISTRICT_WEEKEND, maps_link
from app.features.places.search import areas_of, find, read_words

from .made_up import TODAY, made_up


@pytest.mark.parametrize(
    ("words", "field", "value"),
    [
        ("shaant jagah", "moods", {"quiet"}),
        ("कोई शांत जगह", "moods", {"quiet"}),
        ("somewhere QUIET, please!", "moods", {"quiet"}),
        ("nashta karna hai", "kinds", {"meal"}),
        ("नाश्ता", "kinds", {"meal"}),
        ("फ़िल्म देखनी है", "kinds", {"film"}),
        ("फिल्म", "kinds", {"film"}),
        ("park mein sair", "kinds", {"park_walk"}),
        ("shakahari khana", "needs", {"veg"}),
        ("non-veg dinner", "needs", set()),
        ("jahan seedhiyan nahi hon", "needs", {"step_free"}),
        ("बिना सीढ़ी", "needs", {"step_free"}),
        ("sasta cafe", "max_price", 1),
        ("muft", "max_price", 0),
        ("Sunday ko free hoon", "max_price", None),
        ("show me somewhere", "kinds", set()),
        ("बैठकर बातें", "topics", {"talk"}),
    ],
)
def test_everyday_words(words, field, value):
    assert getattr(read_words(words), field) == value


def test_areas_are_found_in_either_script():
    areas = areas_of([made_up(), made_up("b", area="MG Road, Church Street, Cubbon Park")])
    assert {"indiranagar", "domlur", "cubbon park"} <= areas
    assert read_words("इंदिरानगर में चाय", areas).areas == ("indiranagar",)
    # The park in the name is not a wish for a park.
    wish = read_words("coffee near Cubbon Park", areas)
    assert (wish.areas, wish.kinds) == (("cubbon park",), {"cafe"})


PLACES = [
    made_up("quiet-cafe", moods=("quiet",), veg="yes", appeal=40),
    made_up("loud-cafe", moods=("lively",), price=3, appeal=60),
    made_up("garden", kind="park_walk", area="Basavanagudi, Jayanagar, JP Nagar", price=0),
    made_up("unchecked-cafe", checked_on=None, moods=("quiet",), veg="yes"),
]


def ids(*args, **more):
    return [p.id for p in find(PLACES, *args, today=TODAY, **more)]


def test_find():
    assert ids() == ["loud-cafe", "garden", "quiet-cafe"]
    assert ids("cafe") == ids(kind="cafe") == ["loud-cafe", "quiet-cafe"]
    assert ids("shaant jagah") == ["quiet-cafe"]
    assert ids("veg") == ids(needs=("veg",)) == ["quiet-cafe"]
    assert ids("cafe", max_price=1) == ids("sasta cafe") == ["quiet-cafe"]
    assert ids(area="Jayanagar") == ids("jayanagar") == ["garden"]
    assert ids(area="Whitefield") == ids("halal") == []


def test_links_are_encoded():
    link = maps_link("Museum of Art & Photography", "कब्बन पार्क")
    parts = urlsplit(link)
    assert (parts.netloc, parts.path) == ("www.google.com", "/maps/search/")
    assert parse_qs(parts.query) == {
        "api": ["1"],
        "query": ["Museum of Art & Photography, कब्बन पार्क, Bengaluru"],
    }
    assert " " not in link and "&+" not in link
    assert DISTRICT_WEEKEND.startswith("https://www.district.in/") and "?" not in DISTRICT_WEEKEND
