from urllib.parse import parse_qs, urlsplit

from app.features.places.links import DISTRICT_WEEKEND, maps_link


def test_a_maps_link_needs_no_key_and_survives_any_name():
    url = urlsplit(maps_link("Chai & Co #2", "Indiranagar", "Bengaluru"))
    assert url.netloc == "www.google.com" and url.path == "/maps/search/"
    assert parse_qs(url.query) == {"api": ["1"], "query": ["Chai & Co #2, Indiranagar, Bengaluru"]}
    assert parse_qs(urlsplit(maps_link("Blue Tokai")).query)["query"] == ["Blue Tokai"]


def test_district_is_only_a_link():
    assert DISTRICT_WEEKEND.startswith("https://www.district.in/") and "?" not in DISTRICT_WEEKEND
