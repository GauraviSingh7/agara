import asyncio
import heapq
from itertools import count

from app.voice.queue import CallQueue, Patience


class Clock:
    """Time that moves only when a test says so."""

    def __init__(self):
        self.now = 0.0
        self._sleepers = []
        self._order = count()

    def __call__(self):
        return self.now

    async def sleep(self, seconds):
        woken = asyncio.get_running_loop().create_future()
        heapq.heappush(self._sleepers, (self.now + seconds, next(self._order), woken))
        await woken

    async def forward(self, seconds):
        end = self.now + seconds
        await settle()
        while self._sleepers and self._sleepers[0][0] <= end:
            self.now, _, woken = heapq.heappop(self._sleepers)
            if not woken.done():
                woken.set_result(None)
            await settle()
        self.now = end


async def settle():
    for _ in range(50):
        await asyncio.sleep(0)


def a_queue(per_minute):
    clock = Clock()
    return CallQueue(per_minute, clock=clock, sleep=clock.sleep), clock


def waiter(queue, clock, went, name, at_screen=True, patience=1000.0):
    async def wait():
        turn = await queue.turn(at_screen, Patience(patience))
        went.append((name, None if turn is None else clock.now))

    return asyncio.create_task(wait())


def test_no_more_than_the_limit_start_in_any_sixty_seconds():
    async def go():
        queue, clock = a_queue(3)
        went = []
        for name in range(3):
            waiter(queue, clock, went, name)
            await clock.forward(10)
        for name in range(3, 6):
            waiter(queue, clock, went, name)
        await clock.forward(100)
        return went

    # Each place opens sixty seconds after it was taken, not all at the turn of a minute.
    assert asyncio.run(go()) == [(0, 0), (1, 10), (2, 20), (3, 60), (4, 70), (5, 80)]


def test_someone_at_a_screen_goes_first_and_each_kind_in_turn():
    async def go():
        queue, clock = a_queue(1)
        went = []
        waiter(queue, clock, went, "first")
        for name, at_screen in [("note a", False), ("ann", True), ("note b", False), ("bo", True)]:
            waiter(queue, clock, went, name, at_screen)
            await settle()
        await clock.forward(300)
        return [name for name, _ in went]

    assert asyncio.run(go()) == ["first", "ann", "bo", "note a", "note b"]


def test_background_work_is_not_left_waiting_for_ever():
    async def go():
        queue, clock = a_queue(1)
        went = []
        waiter(queue, clock, went, "first")
        waiter(queue, clock, went, "note", at_screen=False)
        for name in range(8):
            waiter(queue, clock, went, name)
        await clock.forward(600)
        return [name for name, _ in went]

    assert asyncio.run(go()) == ["first", 0, 1, 2, 3, "note", 4, 5, 6, 7]


def test_someone_who_cannot_be_served_in_time_hears_at_once():
    async def go():
        queue, clock = a_queue(1)
        await queue.turn(True, Patience(0))
        patience = Patience(6)
        return await queue.turn(True, patience), clock.now, patience.left

    assert asyncio.run(go()) == (None, 0, 6)


def test_waiting_behind_others_ends_at_the_limit():
    async def go():
        queue, clock = a_queue(1)
        went = []
        waiter(queue, clock, went, "first")
        await clock.forward(55)
        waiter(queue, clock, went, "ann")
        waiter(queue, clock, went, "bo", patience=6)
        await clock.forward(100)
        return went

    # One place opens at 60 and goes to Ann. The next is far past what Bo can wait.
    assert asyncio.run(go()) == [("first", 0), ("ann", 60), ("bo", None)]


def test_a_cancelled_waiter_leaves_and_uses_no_place():
    async def go():
        queue, clock = a_queue(1)
        went = []
        waiter(queue, clock, went, "first")
        gone = waiter(queue, clock, went, "gone")
        waiter(queue, clock, went, "next")
        await settle()
        gone.cancel()
        await clock.forward(200)
        return went

    assert asyncio.run(go()) == [("first", 0), ("next", 60)]


def test_a_pause_holds_everyone():
    async def go():
        queue, clock = a_queue(10)
        went = []
        queue.pause(4)
        waiter(queue, clock, went, "ann")
        waiter(queue, clock, went, "note", at_screen=False)
        waiter(queue, clock, went, "hurried", patience=3)
        await clock.forward(10)
        return went

    assert asyncio.run(go()) == [("hurried", None), ("ann", 4), ("note", 4)]


def test_a_turn_given_back_goes_to_the_next():
    async def go():
        queue, clock = a_queue(1)
        went = []
        turn = await queue.turn(True, Patience(0))
        waiter(queue, clock, went, "next")
        await settle()
        queue.give_back(turn)
        await settle()
        return went

    assert asyncio.run(go()) == [("next", 0)]
