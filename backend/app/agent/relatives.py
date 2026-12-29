"""Relatives whose words differ by one sound. The AI once took दादाजी (grandfather) for Dadi
(grandmother), and a message to the wrong grandparent is the worst mistake this app can make."""

import re

from .alphabets import in_devanagari

_SAME = [
    {"dada", "दादा", "ਦਾਦਾ"},
    {"dadi", "दादी", "ਦਾਦੀ"},
    {"nana", "नाना", "ਨਾਨਾ"},
    {"nani", "नानी", "ਨਾਨੀ"},
    {"chacha", "chachu", "kaka", "चाचा", "चाचू", "काका", "ਚਾਚਾ", "ਚਾਚੂ"},
    {"chachi", "kaku", "चाची", "काकू", "ਚਾਚੀ"},
    {"mama", "mamu", "मामा", "मामू", "ਮਾਮਾ", "ਮਾਮੂ"},
    {"mami", "मामी", "ਮਾਮੀ"},
    {"mausa", "masar", "मौसा", "ਮਾਸੜ"},
    {"mausi", "masi", "मौसी", "मासी", "मावशी", "ਮਾਸੀ"},
    {"tau", "taya", "ताऊ", "ताया", "ਤਾਇਆ"},
    {"tai", "ताई", "ਤਾਈ"},
    # Either grandfather or either grandmother, in the languages that have one word for both.
    {"ajoba", "aajoba", "ajja", "thatha", "thata", "tatayya", "muthachan", "muthassan", "appuppan"}
    | {"आजोबा", "ಅಜ್ಜ", "ತಾತ", "தாத்தா", "తాత", "తాతయ్య", "മുത്തച്ഛ", "മുത്തശ്ശ", "അപ്പൂപ്പ", "ଅଜା", "ଜେଜେ"},
    {"aji", "aaji", "ajji", "paati", "patti", "ammamma", "nanamma", "ammumma", "muthassi", "jejema"}
    | {"आजी", "ಅಜ್ಜಿ", "பாட்டி", "అమ్మమ్మ", "నానమ్మ", "അമ്മൂമ്മ", "മുത്തശ്ശി", "ଆଈ", "ଜେଜେମା", "દાદીમા"},
]

# What Marathi writes onto a name, in the letters of Hindi, which writes such words apart.
MARATHI_ENDING = re.compile("^(.{2,}?)ं?(ला|शी|ने|नी|चा|ची|चे|चं|च्या|च्याशी|ना|कडे|साठी|सोबत)$")

# The alphabets whose words take their endings without a space.
_ENDINGS_JOINED = re.compile("[\u0980-\u09ff\u0a80-\u0dff]")


def are_different(said: str, nickname: str) -> bool:
    """True when both are words for relatives, and not for the same one."""
    one, other = _relative(said), _relative(nickname)
    return one is not None and other is not None and one != other


def is_someone_else(said: str, nickname: str) -> bool:
    """True when they said a word for a relative, and this person is not that relative."""
    return _relative(said) is not None and _relative(said) != _relative(nickname)


def _relative(name: str) -> int | None:
    # "Dada ji", "दादाजी" and "ਦਾਦਾ ਜੀ" are all Dada. "Aji" is a word of its own.
    word = re.sub(r"(?<=...)[\s-]*(ji|जी|ਜੀ)$", "", name.strip().casefold())
    number = next((number for number, words in enumerate(_SAME) if word in words), None)
    if number is None and _ENDINGS_JOINED.match(word):
        # "ಅಜ್ಜಿಗೆ" is "to Ajji", which only begins like Ajja.
        begins = [
            (len(own), n) for n, words in enumerate(_SAME) for own in words if word.startswith(own)
        ]
        if begins:
            return max(begins)[1]
        # The alphabets are laid out alike, so "દાદી" is "दादी".
        hindi = in_devanagari(word)
        return None if hindi == word else _relative(hindi)
    if number is None and (found := MARATHI_ENDING.match(word)):
        # "आजोबांशी" is "with Ajoba".
        return _relative(found[1])
    return number
