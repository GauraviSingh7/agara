"""Matching, the one answer for everything else, the limits, and what is kept."""

from datetime import datetime

import pytest

from app.features.nearby import service
from app.features.nearby.models import MATCH, NO_PLAN, Pair
from app.voice.context import INDIA

from .conftest import DADI, FAR, HERE, NEAR, OM, RIYA

PLAIN = (200, NO_PLAN.model_dump_json().encode())


def answered(response):
    return response.status_code, response.content


@pytest.mark.parametrize("second", [HERE, NEAR])
def test_two_who_both_press_nearby_match_once(both, second):
    both.on()
    assert answered(both.press(OM)) == PLAIN
    assert both.press(RIYA, cell=second).json() == MATCH.model_dump()
    assert both.told == [Pair.of(OM, RIYA)]


def test_the_same_typed_area_matches(both):
    both.on()
    both.press(OM, area="Indiranagar")
    assert both.press(RIYA, area="  indiranagar ").json()["matched"]


@pytest.mark.parametrize(
    "first, second",
    [
        ({"cell": HERE}, {"cell": FAR}),
        ({"area": "indiranagar"}, {"area": "domlur"}),
        ({"area": "indiranagar"}, {"cell": HERE}),
        ({"cell": HERE}, {"area": "mg road"}),
    ],
)
def test_bad_luck_is_the_one_answer(both, first, second):
    both.on()
    assert answered(both.press(OM, **first)) == PLAIN
    assert answered(both.press(RIYA, **second)) == PLAIN
    assert both.told == []


def test_not_switched_on_by_them(both):
    both.on(OM)
    assert answered(both.press(OM)) == PLAIN
    # And it is used up all the same.
    assert both.state(OM)["can_press"] is False


def test_not_switched_on_by_me(both):
    both.on(RIYA)
    both.press(RIYA)
    assert answered(both.press(OM)) == PLAIN
    assert both.told == []


def test_they_switched_off(both):
    both.on()
    both.press(RIYA)
    both.off(RIYA)
    assert answered(both.press(OM)) == PLAIN


@pytest.mark.parametrize("how_long", [{"hours": 2}, {"hours": 5}])
def test_an_expired_press(both, how_long):
    """A button press lasts two hours at most, whatever time was asked for."""
    both.on()
    both.press(OM, hours=8)
    both.clock.pass_(**how_long)
    assert answered(both.press(RIYA)) == PLAIN
    assert both.state(OM)["pressed_until"] is None


def test_a_typed_area_lasts_until_midnight_at_most(both):
    both.on()
    both.press(OM, area="domlur", days=3)
    until = datetime.fromisoformat(both.state(OM)["pressed_until"])
    assert until == datetime(2026, 12, 28, tzinfo=INDIA)
    both.clock.pass_(hours=6)
    assert answered(both.press(RIYA, area="domlur")) == PLAIN


def test_the_limit_used_up(both):
    both.on()
    both.press(OM, cell=FAR)
    both.press(RIYA)
    assert answered(both.press(OM)) == PLAIN
    assert both.told == []


def test_the_disk_failing(both, monkeypatch):
    def broken(*_):
        raise RuntimeError("no")

    both.on()
    both.press(OM)
    monkeypatch.setattr("h3.grid_disk", broken)
    assert answered(both.press(RIYA)) == PLAIN


def test_the_store_failing(both, monkeypatch):
    async def broken(*_):
        raise RuntimeError(f"could not keep {HERE}")

    both.on()
    monkeypatch.setattr(both.nearby.store, "press", broken)
    assert answered(both.press(OM)) == PLAIN


def test_only_both_ways_round(both):
    both.on()
    both.press(OM)
    both.nearby.directory.circles[OM] = []
    assert answered(both.press(RIYA)) == PLAIN
    assert both.told == []


def test_someone_without_the_app(both):
    headers = {"x-user": "1"}
    path = f"/v1/nearby/{DADI}"
    body = {"cell": HERE, "until": "2026-12-27T19:00:00+05:30"}
    assert answered(both.client.post(f"{path}/press", json=body, headers=headers)) == PLAIN
    on = both.client.put(path, json={"adult": True}, headers=headers)
    assert on.status_code == 422


def test_nothing_of_anothers_is_reachable(both):
    headers = {"x-user": "3"}
    path = f"/v1/nearby/{DADI}"
    for method, end in [("GET", ""), ("DELETE", ""), ("DELETE", "/press")]:
        assert both.client.request(method, path + end, headers=headers).status_code == 404


@pytest.mark.parametrize("body", [{}, {"adult": False}, {"adult": True, "for": "me"}])
def test_switching_on_needs_an_adult(both, body):
    assert both.ask("PUT", OM, **body).status_code == 422


@pytest.mark.parametrize(
    "place",
    [
        {},
        {"cell": HERE, "area": "domlur"},
        {"cell": HERE, "lat": 12.97, "lng": 77.59},
        {"area": "domlur", "position": [12.97, 77.59]},
        {"cell": "12.9716,77.5946"},
        # Resolution 8 and 6: too exact, and too rough.
        {"cell": "8860145b49fffff"},
        {"cell": "86601459fffffff"},
        {"area": "12.9716, 77.5946"},
    ],
)
def test_only_a_known_area_or_a_resolution_7_cell_is_taken(both, place):
    both.on()
    response = both.ask("POST", OM, "/press", until="2026-12-27T19:00:00+05:30", **place)
    assert response.status_code == 422
    # A refused request uses nothing up.
    assert both.state(OM)["can_press"] is True


@pytest.mark.parametrize("until", ["2026-12-27T17:00:00+05:30", "2026-12-27T19:00:00"])
def test_a_time_that_is_past_or_has_no_zone(both, until):
    both.on()
    assert both.ask("POST", OM, "/press", cell=HERE, until=until).status_code == 422


def test_a_persons_own_side_looks_the_same_matched_or_not(both):
    both.on()
    both.press(OM)
    alone = both.state(OM)
    both.press(RIYA)
    assert both.state(OM) == alone
    assert alone["can_press"] is False and alone["press_again_on"] == "2026-12-28"


def test_what_the_other_did_never_shows(both):
    both.on(OM)
    before = both.state(OM)
    both.on(RIYA)
    both.press(RIYA)
    assert both.state(OM) == before


def test_one_a_day_and_two_in_seven_days(both):
    both.on()
    both.press(OM, cell=FAR)
    both.clock.pass_(days=1)
    both.press(OM, cell=FAR)
    assert both.state(OM)["press_again_on"] == "2027-01-03"
    both.clock.pass_(days=5)
    both.press(RIYA)
    assert answered(both.press(OM)) == PLAIN
    both.clock.pass_(days=1)
    both.press(RIYA)
    assert both.press(OM).json()["matched"]


def test_midnight_in_india_starts_the_day_and_a_match_is_not_made_twice(both):
    both.on()
    both.clock.pass_(hours=5, minutes=30)
    both.press(OM, hours=2)
    assert both.press(RIYA, hours=2).json()["matched"]
    both.clock.pass_(hours=1)
    # A new day for Om while Riya's press is still running: it has no place left to match.
    assert answered(both.press(OM)) == PLAIN
    assert len(both.told) == 1


def test_a_hook_that_fails_does_not_undo_the_match(both):
    async def broken(pair):
        raise RuntimeError("chat is down")

    both.nearby.on_match.insert(0, broken)
    both.on()
    both.press(OM)
    assert both.press(RIYA).json()["matched"]
    assert len(both.told) == 1


def test_press_stop_move_press_again_gives_nothing_new(both):
    """The attack from the notes: find where someone is by trying places one after another."""
    both.on()
    both.press(RIYA)
    assert answered(both.press(OM, cell=FAR)) == PLAIN
    before = both.state(OM)
    for trick in ("stop", "switch off and on"):
        if trick == "stop":
            both.stop(OM)
        else:
            both.off(OM)
            both.on(OM)
        # Standing exactly where Riya is makes no difference any more.
        assert answered(both.press(OM, cell=HERE)) == PLAIN, trick
        assert answered(both.press(OM, area="indiranagar")) == PLAIN, trick
    assert both.state(OM) == before | {"pressed_until": None}
    assert both.told == []


def test_stop_deletes_the_place_and_expired_presses_are_deleted(both):
    store = both.nearby.store

    def kept():
        async def read():
            return [
                (await store.own(o, t, both.clock.time.date()))[1:]
                for o, t in ((OM, RIYA), (RIYA, OM))
            ]

        return both.client.portal.call(read)

    both.on()
    both.press(OM)
    both.press(RIYA, cell=FAR, hours=2)
    both.stop(OM)
    assert kept()[0][0] is None and len(kept()[0][1]) == 1

    both.clock.pass_(hours=3)
    assert both.client.portal.call(service.delete_expired, both.nearby) == 1
    # The days that limit pressing stay.
    assert [(press, len(days)) for press, days in kept()] == [(None, 1), (None, 1)]
    both.clock.pass_(days=7)
    both.client.portal.call(service.delete_expired, both.nearby)
    assert [days for _, days in kept()] == [[], []]


def test_a_match_keeps_no_place(both):
    both.on()
    both.press(OM)
    both.press(RIYA)
    for owner, other in ((OM, RIYA), (RIYA, OM)):
        press = both.client.portal.call(
            both.nearby.store.own, owner, other, both.clock.time.date()
        )[1]
        assert (press.area, press.cell) == (None, None)


def test_the_areas_a_press_can_name(both):
    listed = both.client.get("/v1/places/areas", headers={"x-user": "1"}).json()
    assert {"id": "indiranagar", "name": "Indiranagar"} in listed and len(listed) == 14
    for area in listed:
        assert area["id"] == area["name"].lower()
