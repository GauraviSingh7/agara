"""Finding places from everyday words, in English, Hindi and Hindi in English letters.

Plain code: the words we know become ordinary fields, and the fields filter the list. Only
places a person has checked can come back (see rules.py). A word we don't know changes nothing.
It does not understand "not": "no film" reads as film.
"""

import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from .models import Kind, Mood, Need, Place
from .rules import today_in_india, usable

# For each thing we can look for: the plain word for it, and the ways people say it.
KINDS: dict[Kind, str] = {
    "cafe": "cafe, café, coffee, kaapi, kaafi, chai, कैफे, कॉफी, चाय",
    "meal": "meal, restaurant, breakfast, lunch, dinner, nashta, naashta, khana, khaana, "
    "नाश्ता, खाना, रेस्टोरेंट",
    "street_food": "street food, chaat, golgappa, gol gappe, pani puri, चाट, गोलगप्पे",
    "park_walk": "park, garden, walk, sair, bagh, baag, bageecha, tehelna, पार्क, बाग, "
    "बगीचा, सैर, टहलना",
    "heritage": "heritage, temple, mandir, fort, qila, monument, विरासत, मंदिर, किला",
    "museum_or_show": "museum, gallery, stage show, play, theatre, theater, natak, exhibition, "
    "planetarium, sangrahalaya, संग्रहालय, म्यूजियम, नाटक, प्रदर्शनी",
    "film": "film, movie, cinema, picture, फिल्म, सिनेमा, पिक्चर",
    "market": "market, bazaar, bazar, shopping, bookshop, book shop, kitab, बाजार, किताब",
}
MOODS: dict[Mood, str] = {
    "quiet": "quiet, peaceful, calm, shaant, shant, shanti, shaanti, sukoon, शांत, शाँत, सुकून",
    "lively": "lively, buzzing, masti, raunak, chahal pahal, मस्ती, रौनक, चहल पहल",
    "outdoors": "outdoors, outdoor, open air, khuli hawa, khuli jagah, खुली हवा, खुली जगह",
    # Not "new" or "naya" alone, which are in New Year and many place names.
    "new": "something new, somewhere new, kuch naya, nayi jagah, कुछ नया, नई जगह",
}
NEEDS: dict[Need, str] = {
    "veg": "veg, vegetarian, pure veg, shakahari, shaakahari, शाकाहारी, वेज",
    "jain": "jain, जैन",
    "halal": "halal, हलाल",
    "step_free": "step free, no stairs, no steps, wheelchair, bina seedhi, seedhi nahi, "
    "seedhiyan nahi, बिना सीढ़ी, सीढ़ी नहीं, सीढ़ियां नहीं, व्हीलचेयर",
    "seating": "seating, seats, sit, baithna, baithne, baithke, बैठना, बैठने, बैठकर",
}
# The most someone wants to pay, as a price band.
PRICES: dict[int, str] = {
    # Not "free" alone, which here usually means free time: "Sunday ko free hoon".
    0: "free entry, free place, for free, muft, mufat, मुफ्त",
    1: "cheap, budget, sasta, sasti, kam kharch, सस्ता, सस्ती",
}
# Things a wish can be about that no field holds. Search by meaning uses these words.
TOPICS: dict[str, str] = {
    "talk": "talk, talking, chat, baatein, baat cheet, बातें, बातचीत",
    "books": "books, book, reading, kitabein, किताबें",
    "music": "music, songs, gaane, sangeet, संगीत, गाने",
    "art": "art, paintings, photography, kala, चित्र, कला",
    "science": "science, stars, vigyan, विज्ञान, तारे",
    "nature": "nature, trees, flowers, plants, lake, hariyali, पेड़, फूल, झील, हरियाली",
    "history": "history, itihaas, purana, इतिहास, पुराना",
}
# How an area is written in Hindi.
_AREAS_IN_HINDI = {
    "इंदिरानगर": "indiranagar",
    "डोमलूर": "domlur",
    "जयनगर": "jayanagar",
    "बसवनगुडी": "basavanagudi",
    "मल्लेश्वरम": "malleshwaram",
    "वसंत नगर": "vasanth nagar",
    "एमजी रोड": "mg road",
    "चर्च स्ट्रीट": "church street",
}
_NOT_VEG = ("non veg", "nonveg", "non vegetarian", "नॉन वेज", "मांसाहारी")


def _plain(text: str) -> str:
    """Lower case, no punctuation, single spaces, and no dot under Hindi letters."""
    letters = []
    for letter in unicodedata.normalize("NFD", text.casefold()):
        if letter == "\u093c":  # फ़िल्म and फिल्म are the same word.
            continue
        # Hindi vowel signs are marks, not letters, so this keeps everything but punctuation.
        letters.append(" " if unicodedata.category(letter)[0] in "PSZC" else letter)
    return f" {' '.join(''.join(letters).split())} "


def _said(text: str, ways: str) -> bool:
    return any(_plain(way) in text for way in ways.split(","))


@dataclass(frozen=True)
class Wish:
    """What code understood from a request. Never the request itself."""

    kinds: frozenset[Kind] = frozenset()
    moods: frozenset[Mood] = frozenset()
    needs: frozenset[Need] = frozenset()
    max_price: int | None = None
    areas: tuple[str, ...] = ()
    topics: frozenset[str] = frozenset()


def areas_of(places: Iterable[Place]) -> set[str]:
    """Each neighbourhood by itself, from areas such as "Indiranagar and Domlur"."""
    return {
        part.strip()
        for place in places
        for part in _plain(place.area.replace(",", " and ")).split(" and ")
        if part.strip()
    }


def area_names(places: Iterable[Place]) -> dict[str, str]:
    """Each neighbourhood as `areas_of` writes it, with its name as the list spells it."""
    return {
        _plain(name).strip(): name.strip()
        for place in places
        for name in place.area.replace(",", " and ").split(" and ")
        if _plain(name).strip()
    }


def read_words(words: str, areas: Iterable[str] = ()) -> Wish:
    text = _plain(words)
    for hindi, english in _AREAS_IN_HINDI.items():
        text = text.replace(_plain(hindi), f" {english} ")
    found_areas = []
    # Longest first, and taken out, so that the park in "Cubbon Park" isn't a wish for a park.
    for area in sorted({_plain(a) for a in areas}, key=len, reverse=True):
        if area in text:
            found_areas.append(area.strip())
            text = text.replace(area, " ")
    for phrase in _NOT_VEG:
        text = text.replace(_plain(phrase), " ")
    return Wish(
        kinds=frozenset(k for k, ways in KINDS.items() if _said(text, ways)),
        moods=frozenset(m for m, ways in MOODS.items() if _said(text, ways)),
        needs=frozenset(n for n, ways in NEEDS.items() if _said(text, ways)),
        max_price=min((p for p, ways in PRICES.items() if _said(text, ways)), default=None),
        areas=tuple(sorted(found_areas)),
        topics=frozenset(t for t, ways in TOPICS.items() if _said(text, ways)),
    )


def find(
    places: Iterable[Place],
    words: str = "",
    area: str | None = None,
    kind: Kind | None = None,
    *,
    needs: Iterable[Need] = (),
    max_price: int | None = None,
    today: date | None = None,
) -> list[Place]:
    """Places we may suggest that fit, the most widely liked first.

    What is passed by name adds to what the words say. A need must be a clear "yes", and a mood
    must be one the team recorded: unknown counts as no. An empty answer means we have nothing
    to suggest, and the caller should say so.
    """
    places = list(places)
    today = today or today_in_india()
    wish = read_words(words, areas_of(places))
    kinds = {kind} if kind else wish.kinds
    areas = (_plain(area).strip(),) if area else wish.areas
    wanted = wish.needs | set(needs)
    most = min((p for p in (max_price, wish.max_price) if p is not None), default=None)

    def fits(place: Place) -> bool:
        return (
            (not kinds or place.kind in kinds)
            and (not areas or any(f" {a} " in _plain(place.area) for a in areas))
            and wish.moods <= set(place.moods)
            and all(getattr(place, need) == "yes" for need in wanted)
            and (most is None or place.price <= most)
        )

    trusted = (usable(place, today) for place in places)
    return sorted(
        (place for place in trusted if place and fits(place)),
        key=lambda place: (-(place.appeal or 50), place.id),
    )
