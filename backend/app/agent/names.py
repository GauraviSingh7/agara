"""Finds the names of people in what was said, whatever letters they are written in.

A voice note in Hindi comes back as "रिया", one in Tamil as "ரியா", and the circle has "Riya", or
has her saved in any of those letters. The rules that keep one person's words away from another look
for names, so they have to know them all.
"""

import re
import unicodedata

from app.voice.context import Person

from .relatives import are_different

_CONSONANTS = dict(
    zip(
        "कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह",
        "k kh g gh n ch chh j jh n t th d dh n t th d dh n p ph b bh m y r l v sh sh s h".split(),
        strict=True,
    )
)
_VOWELS = dict(zip("अआइईउऊएऐओऔऋ", "a a i i u u e ai o au ri".split(), strict=True))
_SIGNS = dict(zip("ािीुूेैोौृ", "a i i u u e ai o au ri".split(), strict=True))
# Letters that only some of the other alphabets have, at their places in Hindi's.
_CONSONANTS |= {"ऩ": "n", "ऱ": "r", "ळ": "l", "ऴ": "l", "य़": "y", "ड़": "r", "ढ़": "r"}
_VOWELS |= {"ऎ": "e", "ऒ": "o"}
_SIGNS |= {"ॆ": "e", "ॊ": "o"}
_NO_VOWEL, _NUKTA = "्", "़"
_NASALS = ("ं", "॰")  # the second is where Punjabi has its own
# How the same sound is written in English letters, as people spell their own names.
_SPELLINGS = [
    ("aa", "a"), ("ee", "i"), ("ii", "i"), ("oo", "u"), ("uu", "u"), ("w", "v"), ("ph", "f"),
    ("z", "j"), ("x", "ks"), ("q", "k"), ("y", "i"),
]  # fmt: skip
# The alphabets of India are laid out alike, so a letter in any of them has its place in Hindi's.
_FIRST, _LAST, _EACH = 0x0900, 0x0D7F, 0x80
_NO_VOWEL_AT = ord(_NO_VOWEL) % _EACH
_BENGALI, _ODIA, _TAMIL = 0x0980, 0x0B00, 0x0B80
_INDIAN = re.compile("[\u0900-\u0d7f]")
_WORD = re.compile("[\\w\u0900-\u0d7f\u200c\u200d]+")
# A letter that goes on, for "is this the end of the word".
MORE = "\\w\u0900-\u0d7f"
# Tamil writes one letter where others tell two or more apart, and Bengali and Odia have no "v".
_ALIKE = {_TAMIL: ("th?|dh?", "kh?|gh?", "p|ph|bh?|f", "chh?|sh?|jh?"), _BENGALI: ("b|v",)}
_ALIKE[_ODIA] = _ALIKE[_BENGALI]
# What Marathi writes onto a name, in the letters of Hindi, which writes such words apart.
_MARATHI = re.compile("^(.{2,}?)(ला|शी|ने|नी|चा|ची|चे|च्या|ना|कडे)$")
# Shorter names than this are too often the beginning of another word.
_LONG_ENOUGH = 4


def names_in(said: str, people: list[Person]) -> dict[str, Person]:
    """Each way a person is named in these words, in small letters. A word that could be two people
    is left out, as is one that only sounds like another relative."""
    words = [(match.start(), match.end()) for match in _WORD.finditer(said)]
    found: dict[str, Person | None] = {}
    for person in people:
        length = len(_WORD.findall(person.nickname))
        for at in range(len(words) - length + 1):
            form = said[words[at][0] : words[at + length - 1][1]]
            form = _without_ending(form, person.nickname)
            if form:
                key = form.casefold()
                found[key] = person if found.get(key, person) == person else None
    return {form: person for form, person in found.items() if person}


def in_order(said: str, people: list[Person]) -> list[Person]:
    """Everyone they name, in the order of the sentence."""
    forms = names_in(said, people)
    if not forms:
        return []
    found = re.finditer(any_of(forms), said, re.IGNORECASE)
    return list({p.id: p for p in (forms[match[0].casefold()] for match in found)}.values())


def one_named(said: str, people: list[Person]) -> Person | None:
    """The only person they named, or None."""
    named = {person.id: person for person in names_in(said, people).values()}
    return next(iter(named.values())) if len(named) == 1 else None


def _without_ending(form: str, nickname: str) -> str | None:
    """The name in this word, or None. Most languages of India write "to" and "with" at its end:
    "ரியாவிடம்" is "ரியா" and "to"."""
    if is_name(form, nickname):
        return form
    spelled = _in_english(nickname)
    if not _INDIAN.match(form) or len(spelled) < _LONG_ENOUGH:
        return None
    if _script(form[0]) == _FIRST:
        found = _MARATHI.match(form)
        return found[1] if found and is_name(found[1], nickname) else None
    ends_open = spelled[-1:].casefold() in "aeiouy"
    for end in range(len(form) - 1, 2, -1):
        # Not in the middle of a letter: "நானும்" is "me too", and not Nana. Only a name that ends in
        # a consonant takes the vowel of its ending: "കബീറിന്" is Kabir.
        is_split = unicodedata.category(form[end]).startswith("M")
        is_cut_off = is_split and (ends_open or ord(form[end]) % _EACH == _NO_VOWEL_AT)
        if not is_cut_off and is_name(form[:end], nickname):
            return form[:end]
    return None


def _script(letter: str) -> int:
    return _FIRST + (ord(letter) - _FIRST) // _EACH * _EACH


def _in_hindi(form: str) -> str:
    """Each letter at its place in the Hindi alphabet."""
    return "".join(
        chr(ord(letter) - _script(letter) + _FIRST) if _FIRST <= ord(letter) <= _LAST else letter
        for letter in form
    )


def _letters(name: str) -> str:
    """To compare a name in two alphabets of India: "রিয়া" is "रिया"."""
    return unicodedata.normalize("NFD", _in_hindi(name)).replace(_NUKTA, "")


def is_name(form: str, nickname: str) -> bool:
    if form.casefold() == nickname.casefold():
        return True
    if are_different(form, nickname):
        return False
    # "Dadiji" is Dadi, and Ajji is still Ajji.
    plain = re.sub(r"(?<=.)[\s-]*(ji|जी|ਜੀ)$", "", form.strip().casefold())
    return any(_sounds_like(each, nickname) for each in (form.casefold(), plain))


def _sounds_like(form: str, nickname: str) -> bool:
    """Either of the two may be in Indian letters, or both. Digits and punctuation have no sound,
    and are never a person."""
    if _INDIAN.search(form) and _INDIAN.search(nickname):
        return _same_letters(form, nickname) or _same_letters(nickname, form)
    # Indian letters can be read in more than one way, so they make the pattern.
    indian, english = (nickname, form) if _INDIAN.search(nickname) else (form, nickname)
    sound = _sound(english)
    return bool(sound) and re.fullmatch(_pattern(indian), sound) is not None


def _same_letters(one: str, other: str) -> bool:
    """For two names in Indian letters. Every vowel that is said is written, except the "a", so
    that one is left out of both. Else it would stand for a written one, and कमल would be कमला.
    Only the first of the two may stand for several letters, as Tamil ones do."""
    pattern = _pattern(one).replace("a?", "")
    sound = _pattern(other, alike=False).replace("a?", "").replace("[nm]", "n").replace("n?", "")
    return bool(sound) and re.fullmatch(pattern, sound) is not None


def any_of(forms: dict[str, Person]) -> str:
    """For a regular expression, the longest first."""
    return "|".join(re.escape(form) for form in sorted(forms, key=len, reverse=True))


def _sound(name: str) -> str:
    """A name in English letters, spelled the simplest way. "Meera" and "Mira" are one."""
    sound = re.sub(r"[^a-z ]", "", name.casefold())
    for written, simple in _SPELLINGS:
        sound = sound.replace(written, simple)
    return re.sub(r"(.)\1+", r"\1", sound)


def _pattern(form: str, alike: bool = True) -> str:
    """Matches the ways these words may be spelled by `_sound`."""
    if not _INDIAN.search(form):
        return re.escape(_sound(form))
    sound = _letters(form, alike)
    for written, simple in _SPELLINGS:
        sound = sound.replace(written, simple)
    return re.sub(r"([a-z])\1+", r"\1", sound)


def _in_english(name: str) -> str:
    """About how they would write it in English letters, to see how long it is and how it ends."""
    if not _INDIAN.search(name):
        return name
    # Hindi does not say the "a" at the end.
    spelled = _letters(name, alike=False).removesuffix("a?")
    return spelled.replace("a?", "a").replace("[nm]", "n").replace("n?", "")


def _letters(form: str, alike: bool) -> str:
    """Indian letters one by one, as a pattern of English ones. With `alike`, a letter that its
    alphabet uses for several sounds matches each of them."""
    shared = _ALIKE.get(_script(_INDIAN.search(form)[0]), ()) if alike else ()
    form = _in_hindi(re.sub("[\u200c\u200d]", "", form))
    # A doubled letter is one sound, as `_sound` has it. Tamil ones are matched as several.
    form = re.sub(f"(.){_NO_VOWEL}(?=\\1)", "", form)
    sound = ""
    for place, letter in enumerate(form):
        after = form[place + 1 : place + 3].replace(_NUKTA, "")[:1]
        if letter in _CONSONANTS:
            # An "a" that is not written may or may not be said: कमला is Kamla, and कृष्ण Krishna.
            is_bare = after not in _SIGNS and after != _NO_VOWEL
            said = _CONSONANTS[letter]
            said = next((f"(?:{each})" for each in shared if re.fullmatch(each, said)), said)
            sound += said + ("a?" if is_bare else "")
        elif letter in _VOWELS or letter in _SIGNS:
            sound += _VOWELS.get(letter) or _SIGNS[letter]
        elif letter in _NASALS:
            sound += "[nm]"
        elif letter == "ँ":
            sound += "n?"
        elif letter == " ":
            sound += " "
    return sound
