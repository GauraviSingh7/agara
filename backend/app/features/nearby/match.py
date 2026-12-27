"""Whether two presses are near each other. Pure: no clock, no store, no words.

The same typed area, or cells at most two steps apart. A typed area and a cell never match.
"""

from datetime import datetime

import h3

from .models import Press

STEPS = 2


def matches(mine: Press, theirs: Press | None, now: datetime) -> bool:
    """Anything that goes wrong is simply not a match."""
    try:
        # Worked out whether or not the other has pressed, so that both take as long.
        near = h3.grid_disk(mine.cell, STEPS) if mine.cell else ()
        if theirs is None or mine.until <= now or theirs.until <= now:
            return False
        if mine.area:
            return mine.area == theirs.area
        return theirs.cell is not None and theirs.cell in near
    except Exception:
        return False
