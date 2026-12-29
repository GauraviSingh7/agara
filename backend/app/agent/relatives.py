"""Relatives whose words differ by one sound. The AI once took दादाजी (grandfather) for Dadi
(grandmother), and a message to the wrong grandparent is the worst mistake this app can make."""

import re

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
    {"ajoba", "aajoba", "आजोबा"},
    {"aji", "aaji", "आजी"},
]

# What Marathi writes onto a name, in the letters of Hindi, which writes such words apart.
MARATHI_ENDING = re.compile("^(.{2,}?)ं?(ला|शी|ने|नी|चा|ची|चे|चं|च्या|च्याशी|ना|कडे|साठी|सोबत)$")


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
    if number is None and (found := MARATHI_ENDING.match(word)):
        # "आजोबांशी" is "with Ajoba".
        return _relative(found[1])
    return number
