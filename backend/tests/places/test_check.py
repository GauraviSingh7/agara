import pytest

from app.features.places import check as checking
from app.features.places.data import load, save
from app.features.places.rules import usable

from .made_up import TODAY, made_up


@pytest.fixture
def listed(tmp_path):
    """Two places that nobody has checked."""
    path = tmp_path / "places.json"
    facts = ("name", "city", "area", "kind", "still_open", "hours", "price", "step_free", "veg")
    save([made_up(i, veg="yes", unchecked=facts, checked_on=None) for i in ("a", "b")], path)
    return path


def run(path, *answers, place="a"):
    said, left = [], iter(answers)
    done = checking.check(place, lambda _: next(left), said.append, path, TODAY)
    assert next(left, None) is None, "not every answer was asked for"
    return done, "\n".join(said)


def test_a_check_is_written_and_read_back(listed):
    before = listed.read_text().splitlines()
    # Then: seats, vegetarian, Jain, halal, moods, minutes, our mark, festivals, area, link.
    done, said = run(listed, *"Asha|phone|yes|ok|2|no|||||quiet|90||||".split("|"))
    assert done and "can now be suggested" in said
    a, b = load(listed)
    assert usable(a, TODAY) and not usable(b, TODAY)
    assert (a.price, a.step_free, a.moods, a.visit_minutes) == (2, "no", ("quiet",), 90)
    source = a.sources["hours"]
    assert (source.checked_by, source.checked_on, source.source_url) == ("Asha", TODAY, None)
    # Enter leaves a listing as it was, still unchecked.
    assert a.veg == "yes" and a.sources["veg"].checked_on is None
    # Only the lines of what was checked changed, plus two new ones and a comma.
    after = listed.read_text().splitlines()
    assert len(after) == len(before) + 2
    assert len(set(after) - set(before)) <= 7


def test_wrong_answers_are_asked_again(listed):
    who = ["", "Asha"]
    how = [
        "a friend said",
        "https://maps.google.co.in/x",
        "https://www.district.in/x",
        "https://www.openstreetmap.org/node/1",
        "https://venue.example/visit",
    ]
    still_open, hours, price = ["maybe", "yes"], ["mon 10", "mon-sat 10-18"], ["9", "1"]
    # Steps, seats, then "?" for the vegetarian listing, and moods refused once.
    rest = "yes||?|||a b c||||||".split("|")
    done, said = run(listed, *who, *how, *still_open, *hours, *price, *rest)
    assert done
    assert "we may not keep facts from there" in said and "Still to check: hours" in said
    a = load(listed)[0]
    assert a.veg == "unknown" and "veg" not in a.sources
    assert a.sources["price"].source_url == "https://venue.example/visit"


def test_nothing_checked_changes_nothing(listed):
    before = listed.read_text()
    done, _ = run(listed, "Asha", "visit", *[""] * 14)
    assert not done and listed.read_text() == before
    assert run(listed, place="nowhere")[0] is False


def test_the_list_puts_the_first_eight_on_top(capsys):
    checking.main(["--list"])
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "0 of 38 places can be suggested."
    top = lines.index("Check these first:")
    assert [line.split(":")[0].strip() for line in lines[top + 1 : top + 9]] == list(checking.FIRST)
    assert "  indian-music-experience: Still to check: still open, hours, price, step-free" in lines
