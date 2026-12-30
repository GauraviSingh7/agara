"""Nudges and talks are kept in one place for the whole process. The demo brings its own."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field

from starlette.types import ASGIApp, Receive, Scope, Send

from app.features.calls import talks as talk_stores
from app.features.nudges import queries as nudge_stores


@dataclass(frozen=True)
class OwnStores:
    nudges: nudge_stores.NudgeStore = field(default_factory=nudge_stores.MemoryNudges)
    talks: talk_stores.TalkStore = field(default_factory=talk_stores.MemoryTalks)

    @contextmanager
    def in_use(self) -> Iterator[None]:
        """Only for the code run in here, and the tasks it starts."""
        with nudge_stores.instead(self.nudges), talk_stores.instead(self.talks):
            yield


class UseOwnStores:
    """Every request to the demo reads and writes the demo's own."""

    def __init__(self, app: ASGIApp, stores: OwnStores):
        self._app, self._stores = app, stores

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        with self._stores.in_use():
            await self._app(scope, receive, send)
