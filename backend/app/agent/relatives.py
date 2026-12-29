"""Relatives whose words differ by one sound. The AI once took दादाजी (grandfather) for Dadi
(grandmother), and a message to the wrong grandparent is the worst mistake this app can make."""

import re

_SAME = [
    {"dada", "दादा", "ਦਾਦਾ"},
    {"dadi", "दादी", "ਦਾਦੀ"},
    {"nana", "नाना", "ਨਾਨਾ"},
    {"nani", "नानी", "ਨਾਨੀ"},
    {"chacha", "chachu", "चाचा", "चाचू", "ਚਾਚਾ", "ਚਾਚੂ"},
    {"chachi", "चाची", "ਚਾਚੀ"},
    {"mama", "mamu", "मामा", "मामू", "ਮਾਮਾ", "ਮਾਮੂ"},
    {"mami", "मामी", "ਮਾਮੀ"},
    {"mausa", "masar", "मौसा", "ਮਾਸੜ"},
    {"mausi", "masi", "मौसी", "मासी", "ਮਾਸੀ"},
    {"tau", "taya", "ताऊ", "ताया", "ਤਾਇਆ"},
    {"tai", "ताई", "ਤਾਈ"},
]


def are_different(said: str, nickname: str) -> bool:
    """True when both are words for relatives, and not for the same one."""
    one, other = _relative(said), _relative(nickname)
    return one is not None and other is not None and one != other


def is_someone_else(said: str, nickname: str) -> bool:
    """True when they said a word for a relative, and this person is not that relative."""
    return _relative(said) is not None and _relative(said) != _relative(nickname)


def _relative(name: str) -> int | None:
    # "Dada ji", "दादाजी" and "ਦਾਦਾ ਜੀ" are all Dada.
    word = re.sub(r"[\s-]*(ji|जी|ਜੀ)$", "", name.strip().casefold())
    return next((number for number, words in enumerate(_SAME) if word in words), None)
