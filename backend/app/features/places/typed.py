"""The area and city a person types. They go into an AI's message, so little is let through."""

import unicodedata

MOST_LETTERS = 60
_ALSO = " ,.-"


def typed_place(text: str) -> str | None:
    """The text with its spaces tidied, or None if it holds anything but letters of any script,
    digits, spaces, commas, dots and hyphens, is too long, or has no letter or digit at all."""
    text = unicodedata.normalize("NFC", text)
    # Looked at before tidying, so that a line break is refused and not turned into a space.
    if not all(c in _ALSO or unicodedata.category(c)[0] in "LM" or c.isdecimal() for c in text):
        return None
    text = " ".join(text.split())
    # A PIN code alone says where to start from too.
    says_something = any(unicodedata.category(c)[0] == "L" or c.isdecimal() for c in text)
    return text if says_something and len(text) <= MOST_LETTERS else None
