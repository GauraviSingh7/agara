"""The alphabets of India are laid out alike, so each letter has its place in Hindi's."""

FIRST, LAST, EACH = 0x0900, 0x0D7F, 0x80


def alphabet_of(letter: str) -> int:
    """The first code point of the alphabet this letter is in."""
    return FIRST + (ord(letter) - FIRST) // EACH * EACH


def in_devanagari(form: str) -> str:
    """Each letter at its place in the Hindi alphabet."""
    return "".join(
        chr(ord(letter) - alphabet_of(letter) + FIRST) if FIRST <= ord(letter) <= LAST else letter
        for letter in form
    )
