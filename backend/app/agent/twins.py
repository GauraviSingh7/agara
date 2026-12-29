"""Reads India's other languages with the rules that are written for Hindi.

They put their words in the same order, so the few words the rules look for are swapped for
their Hindi twins, and one set of rules serves them all. The result is only ever looked at: it must
never be kept, sent or shown, as it is no longer what the person said. Bengali adds endings to
words and writes its own digits, so `bengali.py` reads it first, in its own way.
"""

import re
import unicodedata
from functools import lru_cache

from . import (
    bengali,
    gujarati,
    kannada,
    malayalam,
    marathi,
    odia,
    punjabi,
    tamil,
    telugu,
)

_GURMUKHI = re.compile("[\u0a00-\u0a7f]+")
# Dots below a Punjabi letter and the mark that doubles one are often left out, so neither is
# compared.
_LEFT_OUT = re.compile("[\u0a3c\u0a71]")
_LETTER = r"\w\u0900-\u0dff"
# Gujarati, Odia, Tamil, Telugu, Kannada and Malayalam, with the marks that only join letters.
_OTHERS = re.compile("[\u0a80-\u0dff][\u0a80-\u0dff\u200c\u200d]*")
# Letters at the end of a Malayalam word that older phones write in three parts.
_CHILLU = {"ണ്\u200d": "ൺ", "ന്\u200d": "ൻ", "ര്\u200d": "ർ", "ല്\u200d": "ൽ", "ള്\u200d": "ൾ"}
# "6ଟାରେ", with nothing between the hour and "o'clock".
_CLOSE_UP = re.compile("(?<=\\d)(?=[\u0a80-\u0dff])")
# Punjabi meets "to" someone where Hindi meets "with" them, and a day or a place may come between.
_PUNJABI_MEETS = re.compile(
    r"(?<!\S)ਨੂੰ(?=(?:\s+[^\s,.!?।]+){0,6}?\s+ਮਿਲ(?:ਣਾ|ਣੀ|ਣ|ਾਂਗੇ)(?![\u0a00-\u0a7f]))"
)
# Marathi words that only mean this next to certain others, as Hindi has them with another meaning.
_MARATHI_IN_PLACE = [
    # "4 ते 6"
    (re.compile(r"(?<=\d)\s*ते\s*(?=\d)"), " से "),
    # "7 मे", the month
    (re.compile(rf"(?<=\d )मे(?:ला)?(?![{_LETTER}])"), "मई"),
    # "हो" on its own or first, which begins no sentence in Hindi but "हो गया" and the like
    (re.compile(r"^\W*हो(?=\s*(?:[,.!।]|$)|\s+(?:चालेल|नक्की|पाठव|करा|ठीक))"), "हाँ"),
    # "आता" first is "now", and later on it is the Hindi "comes"
    (re.compile(rf"^\W*आता(?![{_LETTER}])"), "अभी"),
    # "रियाच्या घरी" and "जानेवारीच्या पहिल्या"
    (re.compile(rf"(?<=[{_LETTER}])च्या(?=\s+(?:घरी|पहिल्या|दुसऱ्या|तिसऱ्या|चौथ्या|शेवटच्या))"), " के"),
    (re.compile(rf"(?<=के )घरी(?![{_LETTER}])"), "घर"),
]


def _joined(word: str) -> str:
    for parts, letter in _CHILLU.items():
        word = word.replace(parts, letter)
    return unicodedata.normalize("NFC", re.sub("[\u200c\u200d]", "", word))


def _plain(text: str) -> str:
    """One spelling for each word. Hindi, Marathi and English are left exactly as they are."""
    text = _OTHERS.sub(lambda word: _joined(word[0]), text)
    return _GURMUKHI.sub(
        lambda word: _LEFT_OUT.sub("", unicodedata.normalize("NFD", word[0])), text
    )


_HINDI = {
    _plain(word): hindi
    for language in (gujarati, kannada, malayalam, marathi, odia, punjabi, tamil, telugu)
    for words, hindi in language.TWINS.items()
    for word in words.split("|")
}
# The longest first, so that "ਯਾਦ ਰੱਖ" is not read as its two words.
_IN_ORDER = sorted(_HINDI, key=len, reverse=True)


def _pattern(word: str) -> str:
    return re.escape(word).replace(r"\*", f"[{_LETTER}]*").replace(r"\ ", r"\s+")


_KNOWN = re.compile(
    rf"(?<![{_LETTER}])(?:"
    + "|".join(f"(?P<w{number}>{_pattern(word)})" for number, word in enumerate(_IN_ORDER))
    + rf")(?![{_LETTER}])",
    re.IGNORECASE,
)


@lru_cache(maxsize=512)
def in_hindi(said: str) -> str:
    """The same words, with the ones the rules know in Hindi. Only for a rule to look at."""
    # Bengali writes the clock its own way, so it has rules of its own.
    said = bengali.in_hindi(said)
    if _OTHERS.search(said):
        said = "".join(str(int(c)) if c.isdigit() and not c.isascii() else c for c in said)
        said = _CLOSE_UP.sub(" ", _plain(said))
    if _GURMUKHI.search(said):
        said = _plain(_PUNJABI_MEETS.sub("ਨਾਲ", said))
    for word, hindi in _MARATHI_IN_PLACE:
        said = word.sub(hindi, said)
    return _KNOWN.sub(lambda found: _HINDI[_IN_ORDER[int(found.lastgroup[1:])]], said)
