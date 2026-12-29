"""Settings the voice half needs. Names match .env.example."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from .phone import international

REPO = Path(__file__).resolve().parents[3]


class VoiceSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO / ".env", env_ignore_empty=True, extra="ignore")

    app_env: str = "production"
    public_url: str = "http://localhost:8000"

    sarvam_api_key: SecretStr | None = None
    sarvam_base_url: str = "https://api.sarvam.ai"
    # Bulbul voices differ per model, so an empty value means "Sarvam's default".
    sarvam_voice: str | None = None
    # The most we spend on Sarvam in one day. A thought costs about 2 rupees.
    sarvam_daily_rupees: int = 50
    # And the most for one person, so that nobody uses up everyone's. About eight voice notes.
    sarvam_daily_rupees_each: int = 15
    # The most for everyone at /demo together, on top of the above, so that visitors never use up
    # what is there for real accounts.
    sarvam_demo_daily_rupees: int = 50
    # Only for a higher Sarvam plan: the most calls a minute on each API. Empty keeps the limits
    # in queue.py, which are for pay as you go.
    sarvam_calls_a_minute: int | None = Field(None, ge=1)
    # Asked once when sarvam-105b is too slow or broken. Empty means no backup.
    sarvam_backup_model: str | None = None
    # The ID of our agent that searches the web for places, from features/places/setup_agent.py.
    # Empty means places are not suggested.
    sarvam_places_agent: str | None = None

    database_url: SecretStr | None = None
    supabase_url: str | None = None
    supabase_service_key: SecretStr | None = None
    storage_bucket: str = "thoughts"
    local_files_dir: Path = REPO / "backend" / ".local" / "files"

    # Encrypts what people tell their agent to remember. Without it, only development remembers.
    encryption_key: SecretStr | None = None

    # Fills the demo with a chat that is under way when it starts. Never with real accounts.
    demo_data: bool = False
    # Your own number, to try the guest page's Call button. Empty shows no button.
    demo_phone: str | None = None

    guest_link_days: int = 7
    guest_replies_per_link: int = 10
    guest_page: Path = REPO / "frontend" / "dist" / "guest.html"

    @field_validator("sarvam_backup_model")
    @classmethod
    def _check_backup(cls, model: str | None) -> str | None:
        # Sarvam also serves other companies' models, and people were told Sarvam reads them.
        if model and not model.startswith("sarvam-"):
            raise ValueError("it must be one of Sarvam's own models, whose names start sarvam-")
        return model

    @field_validator("demo_phone")
    @classmethod
    def _check_phone(cls, number: str | None) -> str | None:
        if number and not international(number):
            raise ValueError("write it with its country code, such as +91 and ten digits")
        return number

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"


@lru_cache
def get_voice_settings() -> VoiceSettings:
    return VoiceSettings()
