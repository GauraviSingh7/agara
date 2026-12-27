"""One search for places: what is sent to Sarvam, what it costs, and what comes back.

Only the city, one or two typed areas, kinds and needs are ever sent. Never a name, a sentence, a
time or a memory, and nothing says which of the two people an area or a need belongs to.
"""

import logging
from dataclasses import dataclass

from app.voice import budget

from .agent import AgentError, SarvamAgent
from .models import Kind, Need, Place
from .verify import places_from

log = logging.getLogger("agara.places")

_KINDS: dict[Kind, str] = {
    "cafe": "cafe",
    "meal": "meal",
    "street_food": "street food",
    "park_walk": "park walk",
    "heritage": "heritage",
    "museum_or_show": "museum or show",
    "film": "film",
    "market": "market",
}
# The needs a search can ask for, in this order whoever has them.
_NEEDS: dict[Need, str] = {
    "veg": "vegetarian",
    "step_free": "wheelchair",
    "halal": "halal",
    "jain": "jain",
}


@dataclass(frozen=True)
class Search:
    city: str
    # One or two, already sorted, so that their order says nothing about whose each is.
    areas: tuple[str, ...]
    kinds: tuple[Kind, ...]
    needs: frozenset[Need]


def message(search: Search) -> str:
    """Everything the agent is told."""
    lines = [
        f"City: {search.city}",
        f"Areas: {'; '.join(search.areas)}",
        f"Kinds: {', '.join(_KINDS[kind] for kind in search.kinds)}",
    ]
    if needs := [word for need, word in _NEEDS.items() if need in search.needs]:
        lines.append(f"Needed: {', '.join(needs)}")
    return "\n".join(lines)


class Finder:
    def __init__(self, agent: SarvamAgent, limit: budget.DailyLimit | None = None):
        self._agent = agent
        self._limit = limit

    async def find(self, search: Search) -> list[Place]:
        """Places we can stand behind. Empty when there are none, or the search could not run."""
        if self._limit and not await self._limit.allows(budget.FIND_PLACES):
            log.warning("model_call purpose=find_places result=daily_limit")
            return []
        try:
            answer = await self._agent.ask(message(search))
        except AgentError:
            return []  # the agent has logged why
        # A place in the other person's own area would all but say where they are. So with two, only
        # places outside both are shown, which is also fairer.
        between = search.areas if len(search.areas) > 1 else ()
        return places_from(answer, search.city, not_in=between)
