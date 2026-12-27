"""What suggestions keep, and where their places come from. One of these lives in the app."""

from dataclasses import dataclass

from app.features.places.finder import Finder

from .searches import SearchCounts
from .store import SetStore
from .taste_store import TasteStore


@dataclass
class Suggestions:
    tastes: TasteStore
    sets: SetStore
    searches: SearchCounts
    # None where places aren't set up, and then none are offered. Tastes can still be saved.
    finder: Finder | None = None
