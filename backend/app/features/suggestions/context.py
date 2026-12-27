"""What suggestions keep, and the list they pick from. One of these lives in the app."""

from collections.abc import Sequence
from dataclasses import dataclass

from app.features.places.models import Place

from .store import SetStore
from .taste_store import TasteStore


@dataclass
class Suggestions:
    tastes: TasteStore
    sets: SetStore
    # Read once, as the list only changes with a new version of the app.
    places: Sequence[Place]
