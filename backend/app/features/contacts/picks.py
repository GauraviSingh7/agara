"""The list from Google, held for a few minutes while someone ticks who to add. Never saved."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID, uuid4

from app.features.moments.models import now

LASTS = timedelta(minutes=10)


@dataclass(frozen=True)
class Pick:
    id: str
    name: str
    phone: str | None


class Picks:
    def __init__(self):
        self._held: dict[UUID, tuple[list[Pick], datetime]] = {}

    def hold(self, owner: UUID, found: list[tuple[str, str | None]]) -> None:
        picks = [Pick(uuid4().hex, name, phone) for name, phone in found]
        self._held[owner] = (picks, now() + LASTS)

    def of(self, owner: UUID) -> list[Pick]:
        picks, until = self._held.get(owner, ([], now()))
        if until <= now():
            self._held.pop(owner, None)
            return []
        return picks

    def forget(self, owner: UUID) -> None:
        self._held.pop(owner, None)
