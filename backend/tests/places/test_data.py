from datetime import UTC, date, datetime, timedelta

import pytest

from app.features.places.data import CREDIT, DATA, ODBL, OFFICIAL, load, save
from app.features.places.hours import read_stretch, read_week, write_stretch
from app.features.places.models import INDIA, Provenance, Stretch, is_open
from app.features.places.rules import checked, missing, usable
from app.features.places.search import find

from .made_up import TODAY, made_up


def test_the_list_loads_with_a_source_for_everything():
    places = load()
    assert len(places) == 38
    for place in places:
        for fact, source in place.sources.items():
            assert place.knows(fact)
            assert source.source_url.startswith("http")
            assert source.source_licence in (ODBL, OFFICIAL)
            assert (ODBL == source.source_licence) == ("openstreetmap.org" in source.source_url)
    assert "openstreetmap.org/copyright" in CREDIT and CREDIT in DATA.read_text("utf-8")


def test_nothing_in_the_list_has_been_checked_or_can_be_suggested():
    places = load()
    assert all(
        s.checked_on is None and s.checked_by is None for p in places for s in p.sources.values()
    )
    for today in (date(2026, 12, 27), date.today(), date(2027, 6, 1)):
        assert not any(usable(p, today) for p in places)
    assert find(places) == []
    assert find(places, "shaant jagah", area="Indiranagar") == []


def test_saving_what_was_loaded_changes_nothing(tmp_path):
    copy = tmp_path / "places.json"
    save(load(), copy)
    assert copy.read_text("utf-8") == DATA.read_text("utf-8")


@pytest.mark.parametrize(
    "broken",
    [
        ('"price": {"value": 0', '"price": {"value": 7'),
        ('"checked_on": null', '"checked_on": "2026-12-01"'),  # with nobody's name
        ('"kind": {"value": "park_walk"', '"kind": {"value": "spa"'),
        ('"city": {', '"town": {'),
        ('"cubbon-park"', '"lalbagh"'),
    ],
)
def test_a_wrong_file_is_refused(tmp_path, broken):
    copy = tmp_path / "places.json"
    copy.write_text(DATA.read_text("utf-8").replace(*broken, 1), "utf-8")
    with pytest.raises(ValueError):
        load(copy)


def test_a_value_needs_a_source_and_a_check_needs_a_name():
    with pytest.raises(ValueError):
        made_up().__class__(id="x", name="X", city="Y", area="Z", kind="cafe")
    with pytest.raises(ValueError):
        Provenance(None, "test", TODAY, None)


@pytest.mark.parametrize(("days_ago", "good"), [(0, True), (60, True), (61, False), (-1, False)])
def test_a_check_is_good_for_sixty_days(days_ago, good):
    place = made_up(checked_on=TODAY - timedelta(days=days_ago))
    assert bool(usable(place, TODAY)) == good


@pytest.mark.parametrize("fact", ["still_open", "hours", "price", "step_free"])
def test_each_required_fact_must_be_checked(fact):
    place = made_up(unchecked=(fact,))
    assert usable(place, TODAY) is None
    assert missing(place, TODAY) == [fact]


def test_what_else_is_not_allowed():
    assert usable(made_up(still_open="no"), TODAY) is None
    assert usable(made_up(hours=read_week("mon-sat 10-20")), TODAY) is None  # no Sunday
    assert usable(made_up(checked_on=None), TODAY) is None
    assert usable(made_up(checked_by="import"), TODAY) is None
    assert not checked(made_up(), "veg", TODAY)
    assert usable(made_up(step_free="no"), TODAY)  # filled in, though it has steps


def test_an_unchecked_listing_reads_as_unknown():
    place = made_up(veg="yes", moods=("quiet",), unchecked=("veg", "moods", "area"))
    trusted = usable(place, TODAY)
    assert (trusted.veg, trusted.moods) == ("unknown", ())
    assert "veg" not in trusted.sources
    assert (trusted.name, trusted.area) == (place.name, place.area)


def test_times_are_read_and_written():
    assert read_stretch("11-00:30") == Stretch(660, 1470)
    assert write_stretch(Stretch(660, 1470)) == "11:00-00:30"
    assert write_stretch(read_stretch("00:00-24:00")) == "00:00-24:00"
    for wrong in ("25-26", "10-10", "ten to six", "10:70-12"):
        with pytest.raises(ValueError):
            read_stretch(wrong)


def test_a_week_in_words():
    week = read_week("mon closed; tue-fri 10-18; sat,sun 12-15:30, 19-23")
    assert week[0] == ()
    assert week[1] == week[4] == (Stretch(600, 1080),)
    assert week[5] == week[6] == (Stretch(720, 930), Stretch(1140, 1380))
    assert read_week("sat-mon 9-10")[0] and read_week("tue 9-10")[0] is None
    for wrong in ("", "10-18", "funday 10-18", "mon 9-10; mon 11-12"):
        with pytest.raises(ValueError):
            read_week(wrong)


def at(day, hour, minute=0):
    """December 2026: the 28th is a Monday."""
    return datetime(2026, 12, day, hour, minute, tzinfo=INDIA)


def test_split_days_and_closed_days():
    week = read_week("mon 12-15:30, 19-23:30; tue closed; wed 9-10")
    assert is_open(week, at(28, 13), 60)
    assert is_open(week, at(28, 16)) is False
    assert is_open(week, at(28, 15), 60) is False
    assert is_open(week, at(29, 13)) is False
    assert is_open(week, at(31, 13)) is None  # Thursday is not listed
    assert is_open(None, at(28, 13)) is None


def test_hours_over_midnight():
    week = read_week("mon 11-00:30; tue closed; wed-sun closed")
    assert is_open(week, at(28, 23, 30), 60)
    assert is_open(week, at(29, 0, 15))
    assert is_open(week, at(29, 0, 45)) is False
    always = read_week("daily 00:00-24:00")
    assert is_open(always, at(28, 23), 120)
    # The same moment given in another zone.
    assert is_open(week, at(29, 0, 15).astimezone(UTC))
