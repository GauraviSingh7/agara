"""Turning public text into numbers, for search by meaning.

Numbers like these can be turned back into much of the text they came from. So only two things
may ever be sent: a public place's own facts, and words from our own short list that code picked
out of a request. Never what a person said, their name, a memory or where they are. The types
below are the only ones an embedder takes, and neither can be made from free text.
"""

import logging
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol, get_args

import httpx

from .models import Kind, Mood, Need, Place
from .search import TOPICS, Wish

log = logging.getLogger("agara.places")

SARVAM_MODEL = "embeddinggemma-2"
WAIT_SECONDS = 5
# Rs 2 for a million tokens, so any call of ours is under a paisa. Counted as one.
PAISE_A_CALL = 1

_PLAIN_WORDS = frozenset((*get_args(Kind), *get_args(Mood), *get_args(Need), *TOPICS))


@dataclass(frozen=True)
class PlaceText:
    """A public place in words, made from its own facts and nothing else."""

    place: Place

    def __post_init__(self):
        if not isinstance(self.place, Place):
            raise TypeError("only a Place can be described")

    @property
    def text(self) -> str:
        place = self.place
        words = [place.name, place.area, place.city, place.kind, *place.moods, *place.festivals]
        words += [need for need in get_args(Need) if getattr(place, need) == "yes"]
        return ", ".join(word.replace("_", " ") for word in words)

    @property
    def prompted(self) -> str:
        # The model was taught with these openings, and finds less without them.
        return f"title: {self.place.name} | text: {self.text}"


@dataclass(frozen=True)
class SearchWords:
    """What to look for, only in words from our own list."""

    words: tuple[str, ...]

    def __post_init__(self):
        if not isinstance(self.words, tuple) or not set(self.words) <= _PLAIN_WORDS:
            # The words are left out of the error, as errors get logged.
            raise ValueError("only words from our own list may be searched by meaning")

    @classmethod
    def of(cls, wish: Wish) -> "SearchWords":
        # The area is left to the plain filter, and never sent.
        found = wish.kinds | wish.moods | wish.needs | wish.topics
        return cls(tuple(sorted(found)))

    @property
    def text(self) -> str:
        return ", ".join(word.replace("_", " ") for word in self.words)

    @property
    def prompted(self) -> str:
        return f"task: search result | query: {self.text}"


Public = PlaceText | SearchWords


class Embedder(Protocol):
    # Vectors from two models can't be compared, so each is stored with its model's name.
    model: str

    async def embed(self, items: Sequence[Public]) -> list[list[float]] | None:
        """One vector for each, in order. None if there are none to be had."""


class NoEmbedder:
    """Until one is set up. The plain search answers."""

    model = "none"

    async def embed(self, items):
        return None


class SarvamEmbedder:
    """https://docs.sarvam.ai/api/token-factory/embeddings-api"""

    model = SARVAM_MODEL

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.sarvam.ai",
        limit=None,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self._key, self._url = api_key, base_url.rstrip("/") + "/v2/embeddings"
        # The app's daily spending limit (voice.budget.DailyLimit), shared with everything else.
        self._limit, self._transport = limit, transport

    async def embed(self, items):
        if not all(isinstance(item, Public) for item in items):
            raise TypeError("only PlaceText and SearchWords may be embedded")
        if not items or (self._limit and not await self._limit.allows(PAISE_A_CALL)):
            return None
        payload = {"model": self.model, "input": [item.prompted for item in items]}
        try:
            async with httpx.AsyncClient(timeout=WAIT_SECONDS, transport=self._transport) as http:
                response = await http.post(
                    self._url, json=payload, headers={"api-subscription-key": self._key}
                )
                response.raise_for_status()
                rows = sorted(response.json()["data"], key=lambda row: row["index"])
                vectors = [[float(x) for x in row["embedding"]] for row in rows]
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as error:
            log.warning("embeddings result=%s", type(error).__name__)
            return None
        sizes = {len(vector) for vector in vectors}
        finite = all(math.isfinite(x) for vector in vectors for x in vector)
        if len(vectors) != len(items) or len(sizes) != 1 or 0 in sizes or not finite:
            log.warning("embeddings result=bad_answer")
            return None
        return vectors
