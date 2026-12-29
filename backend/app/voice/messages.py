"""Our own lines that reach people outside the app's screens: in WhatsApp, its preview, a reminder.

They are in messages.json, one block for each language that words can be carried into. Hindi and
others change a verb with the sender, so the lines are said without one that would. None has an
emoji, which some versions of WhatsApp on a computer showed as a broken character.
"""

import json
from dataclasses import dataclass
from pathlib import Path

from .languages import normalise


@dataclass(frozen=True)
class Messages:
    # In the preview of a link, which shows on a locked phone and so never says what is in it.
    title: str
    meet_title: str
    tap: dict[str, str]
    no_app: str
    # What goes into WhatsApp with the link: who it is from, what it is, and that nothing has to be
    # installed, so that it does not read as a link from a stranger.
    share: str
    thing: dict[str, str]
    open_link: dict[str, str]
    ask_to_talk: str
    ask_to_meet: str
    # To link two accounts, with a line for someone who does not know the sender.
    invite: str
    # Sent with the times by someone who wrote no line of their own.
    line: str
    line_to_meet: str
    # What a reminder to ring somebody says.
    call: str


_FILE = Path(__file__).with_name("messages.json")
MESSAGES = {
    f"{code}-IN": Messages(**lines)
    for code, lines in json.loads(_FILE.read_text(encoding="utf-8")).items()
}


def messages_in(language: str | None) -> Messages:
    return MESSAGES[normalise(language) or "en-IN"]
