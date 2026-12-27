"""Nothing the AI added may ever be sent or shown in someone's name."""

import re

from .names import MORE
from .plain_words import split_words


def only_their_words(words: str | None, said: str) -> str | None:
    """These words, if every one of them was said."""
    if words is None:
        return None
    return words if split_words(words) <= split_words(said) else None


def in_whole_words(part: str | None, said: str) -> str | None:
    """Their own words in one piece, or None. The AI now and then leaves off the end of a long
    word."""
    if part and part in said:
        begin, end = said.find(part), said.find(part) + len(part)
        end += re.match(f"[{MORE}]*", said[end:]).end()
        return said[begin:end]
    return only_their_words(part, said)
