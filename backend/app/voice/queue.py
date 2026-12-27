"""Everyone's turn to call Sarvam, so that we stay under its limits of calls a minute.

Each Sarvam API has a limit of its own, so each has its own line.

Without this, a busy minute ends with Sarvam refusing everyone at once, and each caller trying
again on its own makes it worse. It counts the calls of this one process, which runs the whole app.
"""

import asyncio
import time
from collections import deque
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

# The calls a minute we start on each API: a little under Sarvam's pay-as-you-go limit, which is 60
# for chat and translation and 150 for speech, as their count and ours start at different moments.
# Both chat models share one limit. https://docs.sarvam.ai/api/getting-started/rate-limits
CALLS_A_MINUTE = {"understand": 55, "translate": 55, "transcribe": 140, "speak": 140}
MINUTE = 60
# With both kinds waiting, this many people at a screen go before one call nobody is watching. A
# note that was sent still moves on, however busy the chat is.
SCREEN_CALLS_AHEAD = 4


@dataclass
class Patience:
    """How many more seconds one piece of work may wait in line, over all of its calls."""

    left: float


class CallQueue:
    def __init__(
        self,
        per_minute: int,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ):
        self._per_minute = per_minute
        self._clock = clock
        self._sleep = sleep
        # When each call of the last minute started, oldest first.
        self._starts: deque[float] = deque()
        self._paused_until = 0.0
        # Who is waiting, first come first: keyed by whether someone is at a screen.
        self._lines: dict[bool, deque[object]] = {True: deque(), False: deque()}
        self._passed_over = 0
        # Set, and replaced, whenever someone waiting might now be able to go or give up.
        self._changed = asyncio.Event()

    async def turn(self, at_screen: bool, patience: Patience) -> float | None:
        """Wait until a call may start, and count it. None if that would take too long.

        What it returns can be handed to `give_back` if the call is not made after all.
        """
        me = object()
        line = self._lines[at_screen]
        line.append(me)
        began = self._clock()
        try:
            while True:
                now = self._clock()
                opens = self._opens(now)
                if opens <= now and self._next() is me:
                    self._go(at_screen)
                    self._starts.append(now)
                    return now
                left = patience.left - (now - began)
                # If no call can start before they must give up, say so now.
                if left <= 0 or opens > now + left:
                    return None
                await self._nap(opens - now if opens > now else left)
        finally:
            patience.left -= self._clock() - began
            # Also when the waiting was cancelled: the next one must not stand behind a ghost.
            if me in line:
                line.remove(me)
            self._wake()

    def give_back(self, turn: float) -> None:
        """The call never went out, so it does not count."""
        if turn in self._starts:
            self._starts.remove(turn)
            self._wake()

    def pause(self, seconds: float) -> None:
        """Sarvam said it is busy, so nobody starts a call for this long."""
        self._paused_until = max(self._paused_until, self._clock() + seconds)
        self._wake()

    def _opens(self, now: float) -> float:
        """The earliest a call may start, which is `now` if one may start now."""
        while self._starts and self._starts[0] + MINUTE <= now:
            self._starts.popleft()
        full = len(self._starts) >= self._per_minute
        room = self._starts[-self._per_minute] + MINUTE if full else now
        return max(now, room, self._paused_until)

    def _next(self) -> object | None:
        screen, background = self._lines[True], self._lines[False]
        if background and (not screen or self._passed_over >= SCREEN_CALLS_AHEAD):
            return background[0]
        return screen[0] if screen else None

    def _go(self, at_screen: bool) -> None:
        self._lines[at_screen].popleft()
        went_ahead = at_screen and self._lines[False]
        self._passed_over = self._passed_over + 1 if went_ahead else 0

    async def _nap(self, seconds: float) -> None:
        """Sleep this long, or less if something changes."""
        timer = asyncio.ensure_future(self._sleep(seconds))
        changed = asyncio.ensure_future(self._changed.wait())
        try:
            await asyncio.wait([timer, changed], return_when=asyncio.FIRST_COMPLETED)
        finally:
            timer.cancel()
            changed.cancel()

    def _wake(self) -> None:
        self._changed.set()
        self._changed = asyncio.Event()


def one_for_each_api(calls_a_minute: int | None = None) -> dict[str, CallQueue]:
    """A line for each API. `calls_a_minute` takes the place of all our limits, on a higher plan."""
    return {api: CallQueue(calls_a_minute or ours) for api, ours in CALLS_A_MINUTE.items()}
