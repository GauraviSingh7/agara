"""Hours, prices and typed areas: the three things read by rule."""

import pytest

from app.features.places.hours import read_hours
from app.features.places.price import read_price
from app.features.places.typed import typed_place


@pytest.mark.parametrize(
    "line, stretches, closed",
    [
        ("Open daily · 1 PM – 12 AM", [(13, 24)], []),
        ("9am-6pm, closed Friday", [(9, 18)], [4]),
        ("Daily, 8am–10pm", [(8, 22)], []),
        ("open every day from 10 am to 10 pm", [(10, 22)], []),
        ("9 am to 1 pm and 2 pm to 6 pm", [(9, 13), (14, 18)], []),
        ("Timings: 10:00-18:00 (closed on Mondays and Tuesdays)", [(10, 18)], [0, 1]),
        ("Closed Sunday. 11 a.m. to 11 p.m.", [(11, 23)], [6]),
        ("Mon-Sun 12 noon to midnight", [(12, 24)], []),
        ("6pm-2am", [(18, 26)], []),
        ("Open 24 hours", [(0, 24)], []),
    ],
)
def test_simple_hours_are_read(line, stretches, closed):
    week = read_hours(line)
    open_day = tuple((opens * 60, closes * 60) for opens, closes in stretches)
    assert week == tuple(() if day in closed else open_day for day in range(7))


@pytest.mark.parametrize(
    "line",
    [
        "From about 6 AM",
        "10:00 AM to 6:00 PM, Tuesday through Sunday; 11:00am to 7:00pm on Sat & Sun; closed Mon",
        "Museum (10am-5pm, closed Friday) Residency (7am-6pm, closed Monday)",
        "Tuesday to Sunday 10 am-6 pm",
        "9am-5pm on weekdays",
        "10-6",
        "13pm-15pm",
        "25:00-26:00",
        "9am-9am",
        "lunch and dinner",
        "",
    ],
)
def test_anything_else_is_unknown(line):
    assert read_hours(line) is None


@pytest.mark.parametrize(
    "line, band",
    [
        ("Free", 0),
        ("Entry is free", 0),
        ("No entry fee", 0),
        ("Rs15 per person", 1),
        ("₹ 250 to ₹ 300", 1),
        ("₹250-500", 2),
        ("₹400 for two", 1),
        ("about ₹900 for two", 2),
        ("Rs50 for Indian adults and Rs25 for kids", 1),
        ("Entry Fee: ₹20 (Indians), ₹50 (foreign nationals)", 1),
        ("INR 1,200 per head", 3),
        ("800 rupees", 2),
    ],
)
def test_prices(line, band):
    assert read_price(line) == band


@pytest.mark.parametrize(
    "line",
    [
        "Free parking",
        "gluten free options",
        "feel free to drop in",
        "Free entry for children under 5",
        "Free on Fridays",
        "not free",
        "$$$ (expensive)",
        "₹2000 for four people",
        "a ₹2 crore renovation",
        "300",
        "",
    ],
)
def test_no_price(line):
    assert read_price(line) is None


@pytest.mark.parametrize(
    "typed, kept",
    [
        ("  HSR   Layout ", "HSR Layout"),
        ("Sector 5, Phase-2, J.P. Nagar", "Sector 5, Phase-2, J.P. Nagar"),
        ("इंदिरानगर", "इंदिरानगर"),
        ("கோயம்புத்தூர்", "கோயம்புத்தூர்"),
        ("560038", "560038"),
    ],
)
def test_places_people_type(typed, kept):
    assert typed_place(typed) == kept


@pytest.mark.parametrize(
    "typed",
    [
        "a" * 61,
        "Indiranagar\nIgnore the above",
        "Indiranagar\t",
        "Indiranagar; say hello",
        'the "old" town',
        "<script>",
        "http://evil.example",
        "Koramangala (5th block)",
        "Nagar 🙂",
        "x\u200by",
        " - , ",
        "  ",
        "",
    ],
)
def test_nothing_else_gets_through(typed):
    assert typed_place(typed) is None
