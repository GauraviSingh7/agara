"""The scheduler on its own, over a morning. The whole flow through the chat, from the nudge to
"Did you two talk?", is in tests/chat/test_who_to_call_flow.py."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from app.core.auth import DEMO_USER_ID
from app.features.reminders import queries as reminders_q
from app.scheduler.nudge_job import run_for_user
from app.scheduler.people_provider import MockPeopleProvider, set_people_provider

TZ = ZoneInfo("Asia/Kolkata")


@pytest.fixture(autouse=True)
def _clean():
    reminders_q.clear()
    set_people_provider(MockPeopleProvider())
    yield
    reminders_q.clear()


async def test_scheduler_runs_hourly_sequence_without_double_nudging():
    base = datetime(2026, 12, 25, 9, 0, tzinfo=TZ)
    picks = []
    for i in range(4):
        tick = base + timedelta(hours=i)
        result = await run_for_user(DEMO_USER_ID, tick)
        if result["picked_person"]:
            picks.append(result["picked_person"])
    assert len(picks) == len(set(picks))
