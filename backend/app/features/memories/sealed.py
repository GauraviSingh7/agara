"""Encrypts what is remembered, so that a copy of the database alone tells nobody anything."""

from cryptography.fernet import Fernet, InvalidToken

_PLAIN = "plain:"


class Seal:
    """Without a key it keeps plain text, which is only allowed on a developer's computer."""

    def __init__(self, key: str | None):
        try:
            self._box = Fernet(key) if key else None
        except ValueError:
            raise RuntimeError(
                "ENCRYPTION_KEY is not a valid key. Make one with: uv run python -c"
                ' "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"'
            ) from None

    def close(self, text: str) -> str:
        return self._box.encrypt(text.encode()).decode() if self._box else _PLAIN + text

    def open(self, sealed: str) -> str | None:
        """None if it was sealed with another key."""
        if sealed.startswith(_PLAIN):
            return sealed.removeprefix(_PLAIN)
        try:
            return self._box.decrypt(sealed).decode() if self._box else None
        except InvalidToken:
            return None
