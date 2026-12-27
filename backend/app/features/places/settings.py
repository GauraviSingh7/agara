"""Settings for places only."""

from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.voice.settings import REPO

from .embed import Embedder, NoEmbedder, SarvamEmbedder


class PlaceSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO / ".env", env_ignore_empty=True, extra="ignore")

    # Search by meaning is off unless someone turns it on, as each call costs a little.
    places_embedder: Literal["none", "sarvam"] = "none"
    sarvam_api_key: SecretStr | None = None
    sarvam_base_url: str = "https://api.sarvam.ai"


@lru_cache
def get_place_settings() -> PlaceSettings:
    return PlaceSettings()


def embedder_from(settings: PlaceSettings, limit=None) -> Embedder:
    if settings.places_embedder == "sarvam" and settings.sarvam_api_key:
        key = settings.sarvam_api_key.get_secret_value()
        return SarvamEmbedder(key, settings.sarvam_base_url, limit)
    return NoEmbedder()
