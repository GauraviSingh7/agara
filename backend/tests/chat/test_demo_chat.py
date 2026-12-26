"""The chat that DEMO_DATA=true starts with."""

import asyncio
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.features.chat import demo
from app.main import create_app
from app.voice.settings import VoiceSettings

from ..conftest import OM, RIYA
from .conftest import cards


@pytest.fixture
def add(context):
    return lambda: asyncio.run(demo.add_demo_chat(context, OM, RIYA))


def test_om_has_a_call_an_answer_and_a_question(om, add, speech, reader):
    add()
    letter, answer, agreed, question = cards(om)
    assert letter["is_mine"] and answer["nickname"] == "Dadi"
    assert answer["thought"]["translation"].startswith("Next time")
    assert (agreed["nickname"], agreed["state"]) == ("Riya", "agreed")
    assert (question["is_mine"], question["state"]) == (False, "asking")
    ahead = [agreed["chosen_start"], *question["options"]]
    assert all(datetime.fromisoformat(start) > datetime.now().astimezone() for start in ahead)
    # Showing the app costs nothing.
    assert speech.calls == [] and reader.asked == []


def test_it_works_like_any_other_chat(om, riya, add, plan):
    add()
    question = cards(om)[-1]
    url = f"/v1/moments/{question['moment_id']}/answer"
    # At this time he has the call with Riya already.
    assert len(question["options"]) == 2
    assert om.post(url, json={"start": question["options"][0]}).status_code == 204
    assert cards(riya)[-1]["state"] == "agreed"


def test_starting_again_adds_nothing_and_a_new_day_starts_fresh(om, add, context, monkeypatch):
    add()
    add()
    assert len(cards(om)) == 4 and len(context.moments.rows) == 2
    tomorrow = demo.now() + timedelta(days=1)
    monkeypatch.setattr(demo, "now", lambda: tomorrow)
    add()
    assert len(context.moments.rows) == 4


@pytest.mark.parametrize("is_on", [True, False])
def test_the_app_adds_it_only_when_asked(tmp_path, is_on):
    voice = VoiceSettings(
        _env_file=None, app_env="development", local_files_dir=tmp_path, demo_data=is_on
    )
    app = create_app(Settings(_env_file=None, app_env="development"), voice)
    with TestClient(app):
        said = {row.words for row in app.state.voice.chat.rows.values()}
    assert ("Tell Dadi I made her dal today" in said) is is_on
