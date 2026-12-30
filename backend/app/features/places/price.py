"""What a visit costs one person, read from a line a web page wrote."""

import re

_CURRENCY = r"(?:₹|(?<![a-z])(?:rs\.?|inr))"
_NUMBER = r"(\d[\d,]*)"
_AMOUNTS = (
    re.compile(rf"{_CURRENCY} ?{_NUMBER}(?: ?(?:-|–|to) ?{_CURRENCY}? ?{_NUMBER})?"),
    re.compile(rf"{_NUMBER} ?rupees"),
)
_FOR_TWO = re.compile(r"\b(?:for (?:two|2)(?: people| persons)?|for a couple|per couple)\b")
_FOR_MORE = re.compile(r"\bfor (?:three|four|five|six|[3-9]|\d\d+)(?: people| persons)\b")
# "Free" alone, or said of getting in. Not "free parking", "gluten free" or "feel free to".
_FREE_ALONE = re.compile(r"(?:(?:entry|admission|price|cost)(?: fee)?(?: is|:)? )?free[ .!]*")
_FREE_ENTRY = re.compile(
    r"\b(?:free (?:entry|admission|of charge|to (?:enter|visit))"
    r"|(?:entry|admission)(?: fee)?(?: is|:)? free|no (?:entry|admission) (?:fee|charge))\b"
)
# Free for some people or on some days is not free.
_ONLY_SOMETIMES = re.compile(r"\b(?:children|kids|students|members|below|under|on \w+days?)\b")


def read_price(line: str) -> int | None:
    """A price band for one, 0 to 3 as in `models.PRICE_BANDS`. None when the line does not say."""
    text = " ".join(line.casefold().split())
    if re.search(r"\b(?:lakhs?|crores?)\b", text) or _FOR_MORE.search(text):
        return None
    amounts = [
        int(number.replace(",", ""))
        for pattern in _AMOUNTS
        for found in pattern.finditer(text)
        for number in found.groups()
        if number
    ]
    if amounts:
        # The dearest of them, so that nobody is taken somewhere above what they want to pay.
        rupees = max(amounts)
        if _FOR_TWO.search(text):
            rupees = (rupees + 1) // 2
        return 0 if rupees == 0 else 1 if rupees <= 300 else 2 if rupees <= 800 else 3
    if _ONLY_SOMETIMES.search(text) or " not " in f" {text} ":
        return None
    return 0 if _FREE_ALONE.fullmatch(text) or _FREE_ENTRY.search(text) else None
