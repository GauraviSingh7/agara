import asyncio
import base64
import json
import logging

import httpx
import pytest

from app.voice.budget import DailyLimit, MemorySpend
from app.voice.pipeline import Voice, carry
from app.voice.queue import CallQueue, Patience, one_for_each_api
from app.voice.sarvam import Sarvam, SpeechError
from app.voice.settings import VoiceSettings


def client(handler):
    return Sarvam("test-key", transport=httpx.MockTransport(handler), retry_after=0)


def test_transcribe_sends_the_documented_fields():
    seen = {}

    def handler(request):
        seen["key"] = request.headers["api-subscription-key"]
        seen["body"] = request.content.decode("utf-8", "replace")
        return httpx.Response(
            200, json={"transcript": " Main theek hoon ", "language_code": "hi-IN"}
        )

    heard = asyncio.run(client(handler).transcribe(b"abc", "audio/webm;codecs=opus", ["Dadi"]))

    assert (heard.text, heard.language) == ("Main theek hoon", "hi-IN")
    assert seen["key"] == "test-key"
    assert (
        "saaras:v4" in seen["body"] and "codemix" not in seen["body"] and '["Dadi"]' in seen["body"]
    )
    # Codec parameters are not part of any documented format.
    assert "codecs" not in seen["body"] and 'filename="note.webm"' in seen["body"]


def test_into_english_uses_the_more_exact_style():
    seen = {}

    def handler(request):
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"translated_text": "Call me"})

    asyncio.run(client(handler).translate("फ़ोन करना", "hi-IN", "en-IN", "Female"))
    assert seen["mode"] == "formal" and "output_script" not in seen
    assert seen["speaker_gender"] == "Female"


def test_translate_and_speak_use_their_own_field_names():
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        if request.url.path == "/translate":
            return httpx.Response(
                200, json={"translated_text": "नमस्ते", "source_language_code": "en-IN"}
            )
        return httpx.Response(200, json={"audios": [base64.b64encode(b"mp3").decode()]})

    async def go():
        sarvam = client(handler)
        translated = await sarvam.translate("Hello", None, "hi-IN")
        return translated, await sarvam.speak("नमस्ते", "hi-IN")

    translated, audio = asyncio.run(go())
    assert translated.text == "नमस्ते" and audio == b"mp3"
    assert bodies[0]["output_script"] == "fully-native" and "speaker_gender" not in bodies[0]
    assert bodies[0]["source_language_code"] == "auto" and bodies[0]["mode"] == "modern-colloquial"
    assert bodies[1]["text"] == "नमस्ते" and bodies[1]["language_code"] == "hi-IN"
    assert "speaker" not in bodies[1]


@pytest.mark.parametrize("status, calls", [(503, 2), (429, 3), (403, 1), (402, 1), (400, 1)])
def test_only_temporary_errors_are_tried_again(status, calls):
    count = 0

    def handler(request):
        nonlocal count
        count += 1
        return httpx.Response(
            status, json={"error": {"code": "some_error", "message": "secret words"}}
        )

    with pytest.raises(SpeechError) as error:
        asyncio.run(client(handler).translate("secret words", "en-IN", "hi-IN"))
    assert count == calls and error.value.reason == "some_error"


def test_logs_never_hold_what_was_said(caplog):
    caplog.set_level(logging.DEBUG, logger="agara.voice")

    def handler(request):
        return httpx.Response(400, json={"error": {"code": "bad", "message": "secret words"}})

    with pytest.raises(SpeechError):
        asyncio.run(client(handler).translate("secret words", "en-IN", "hi-IN"))
    assert "purpose=translate" in caplog.text and "secret" not in caplog.text


@pytest.mark.parametrize(
    "body", [{}, {"audios": None}, {"audios": ["not base64!"]}, {"audios": []}]
)
def test_a_strange_answer_is_an_error_not_a_crash(body):
    with pytest.raises(SpeechError):
        asyncio.run(client(lambda r: httpx.Response(200, json=body)).speak("hi", "hi-IN"))


FORM = {"type": "object", "properties": {"day": {"type": "string"}}}


def filled_in(content, finish_reason="stop"):
    choice = {"message": {"content": content}, "finish_reason": finish_reason}
    return httpx.Response(200, json={"choices": [choice]})


def test_a_form_is_filled_in_strictly():
    seen = {}

    def handler(request):
        seen.update(json.loads(request.content), path=request.url.path)
        return filled_in('{"day": "sunday"}')

    filled = asyncio.run(client(handler).fill_in(FORM, "Fill it in.", "Sunday please"))
    assert filled == {"day": "sunday"}
    assert seen["path"] == "/v2/chat/completions" and seen["model"] == "sarvam-105b"
    assert seen["response_format"]["json_schema"] == {
        "name": "form",
        "strict": True,
        "schema": FORM,
    }
    assert [m["role"] for m in seen["messages"]] == ["system", "user"]


@pytest.mark.parametrize(
    "answer",
    [
        filled_in('{"day": "sun', "length"),
        filled_in('{"day": "sunday"}', "length"),
        filled_in("[]"),
        filled_in(None),
        httpx.Response(200, json={"choices": []}),
    ],
)
def test_a_half_filled_form_is_an_error(answer):
    with pytest.raises(SpeechError) as error:
        asyncio.run(client(lambda r: answer).fill_in(FORM, "", ""))
    assert error.value.reason == "bad_answer"


def test_a_form_that_breaks_off_is_filled_in_once_more():
    answers = [filled_in('{"day": "sun', "length"), filled_in('{"day": "sunday"}')]
    sarvam = client(lambda r: answers.pop(0))
    assert asyncio.run(sarvam.fill_in(FORM, "", "")) == {"day": "sunday"}


def test_nothing_is_called_once_the_day_is_spent():
    calls = []

    def handler(request):
        calls.append(request.url.path)
        return httpx.Response(200, json={"translated_text": "नमस्ते"})

    async def go():
        sarvam = Sarvam(
            "test-key",
            limit=DailyLimit(MemorySpend(), rupees=1),
            transport=httpx.MockTransport(handler),
        )
        await sarvam.translate("a" * 400, "en-IN", "hi-IN")  # 80 paise
        await sarvam.translate("a" * 400, "en-IN", "hi-IN")

    with pytest.raises(SpeechError) as error:
        asyncio.run(go())
    assert error.value.reason == "daily_limit" and calls == ["/translate"]


@pytest.mark.parametrize(
    "call, tries",
    [
        (lambda sarvam: sarvam.fill_in(FORM, "", ""), 2),
        (lambda sarvam: sarvam.translate("hello", "en-IN", "hi-IN"), 1),
    ],
)
def test_only_the_quick_call_is_tried_again_after_a_timeout(call, tries):
    count = 0

    def handler(request):
        nonlocal count
        count += 1
        raise httpx.ReadTimeout("slow")

    with pytest.raises(SpeechError) as error:
        asyncio.run(call(client(handler)))
    assert count == tries and error.value.reason == "timeout"


def lines(per_minute, **others):
    """A line for each API, with a clock that stands still."""
    made = {api: CallQueue(per_minute, clock=lambda: 0.0) for api in one_for_each_api()}
    return made | others


def a_full_queue():
    """One call a minute, and it has just been made. Nobody can wait that long."""
    queue = CallQueue(1, clock=lambda: 0.0)
    asyncio.run(queue.turn(True, Patience(0)))
    return queue


@pytest.mark.parametrize(
    "call",
    [
        lambda sarvam: sarvam.fill_in(FORM, "", ""),
        lambda sarvam: sarvam.transcribe(b"abc", "audio/webm"),
        lambda sarvam: sarvam.translate("hello", "en-IN", "hi-IN"),
        lambda sarvam: sarvam.speak("hello", "en-IN"),
    ],
)
def test_a_full_line_is_busy_with_no_call_and_no_cost(call):
    calls, spend = [], MemorySpend()
    sarvam = Sarvam(
        "test-key",
        limit=DailyLimit(spend, rupees=1),
        transport=httpx.MockTransport(calls.append),
        queues=dict.fromkeys(one_for_each_api(), a_full_queue()),
        backup_model="sarvam-backup",
    )
    with pytest.raises(SpeechError) as error:
        asyncio.run(call(sarvam))
    assert error.value.reason == "busy" and not calls and not spend.days


def test_a_call_refused_for_the_day_leaves_its_turn_to_others():
    async def go():
        queues = lines(1)
        queue = queues["translate"]
        sarvam = Sarvam("test-key", limit=DailyLimit(MemorySpend(), rupees=0), queues=queues)
        with pytest.raises(SpeechError) as error:
            await sarvam.translate("hello", "en-IN", "hi-IN")
        return error.value.reason, await queue.turn(True, Patience(0))

    assert asyncio.run(go()) == ("daily_limit", 0.0)


def test_every_retry_takes_its_own_turn():
    count = 0

    def handler(request):
        nonlocal count
        count += 1
        return httpx.Response(429)

    sarvam = Sarvam(
        "test-key", transport=httpx.MockTransport(handler), retry_after=0, queues=lines(2)
    )
    with pytest.raises(SpeechError) as error:
        asyncio.run(sarvam.translate("hello", "en-IN", "hi-IN"))
    # The third try is allowed, but there is no turn left for it.
    assert count == 2 and error.value.reason == "busy"


class Pauses(CallQueue):
    def __init__(self):
        super().__init__(100)
        self.pauses = []

    def pause(self, seconds):
        self.pauses.append(seconds)


@pytest.mark.parametrize(
    "headers, pauses",
    [({"Retry-After": "3"}, [3, 3, 3]), ({"Retry-After": "90"}, [10, 10, 10]), ({}, [0, 0, 0])],
)
def test_a_busy_answer_pauses_everyone(headers, pauses):
    queue, others = Pauses(), Pauses()
    sarvam = Sarvam(
        "test-key",
        transport=httpx.MockTransport(lambda r: httpx.Response(429, headers=headers)),
        retry_after=0,
        queues=dict.fromkeys(one_for_each_api(), others) | {"translate": queue},
    )
    with pytest.raises(SpeechError):
        asyncio.run(sarvam.translate("hello", "en-IN", "hi-IN"))
    # Only the API that said it was busy.
    assert queue.pauses == pauses and others.pauses == []


def test_a_full_line_does_not_hold_up_another_api():
    sarvam = Sarvam(
        "test-key",
        transport=httpx.MockTransport(lambda r: GOOD),
        queues=lines(5, translate=a_full_queue()),
    )
    assert asyncio.run(sarvam.fill_in(FORM, "", "")) == {"day": "sunday"}


class Kinds(CallQueue):
    def __init__(self):
        super().__init__(100)
        self.at_screen = []

    async def turn(self, at_screen, patience):
        self.at_screen.append(at_screen)
        return await super().turn(at_screen, patience)


def test_a_note_already_sent_is_written_down_after_those_who_are_waiting():
    listening = Kinds()
    sarvam = Sarvam(
        "test-key",
        transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"transcript": "hi"})),
        queues=lines(5, transcribe=listening),
    )

    async def go():
        async def save(changes):
            pass

        await carry(sarvam, Voice(b"abc", "audio/webm"), "en-IN", save)
        await sarvam.transcribe(b"abc", "audio/webm")

    asyncio.run(go())
    assert listening.at_screen == [False, True]


@pytest.mark.parametrize("override, understand, speak", [(None, 55, 140), (190, 190, 190)])
def test_one_setting_replaces_every_limit(override, understand, speak):
    queues = one_for_each_api(override)

    async def fits(queue):
        turns = 0
        while await queue.turn(True, Patience(0)) is not None:
            turns += 1
        return turns

    assert asyncio.run(fits(queues["understand"])) == understand
    assert asyncio.run(fits(queues["speak"])) == speak


def with_backup(main, backup):
    """A client whose two models answer as told, and the list of models it asked."""
    asked = []

    def handler(request):
        model = json.loads(request.content)["model"]
        asked.append(model)
        answer = main if model == "sarvam-105b" else backup
        if isinstance(answer, Exception):
            raise answer
        return answer

    sarvam = Sarvam(
        "test-key",
        transport=httpx.MockTransport(handler),
        retry_after=0,
        backup_model="sarvam-backup",
    )
    return sarvam, asked


GOOD = filled_in('{"day": "sunday"}')


@pytest.mark.parametrize(
    "failure", [httpx.ReadTimeout("slow"), httpx.Response(500), httpx.Response(504)]
)
def test_the_backup_is_asked_when_the_model_is_slow_or_broken(failure, caplog):
    caplog.set_level(logging.INFO, logger="agara.voice")
    sarvam, asked = with_backup(failure, GOOD)
    assert asyncio.run(sarvam.fill_in(FORM, "", "secret words")) == {"day": "sunday"}
    assert asked[-1] == "sarvam-backup" and asked.count("sarvam-backup") == 1
    assert "model=sarvam-backup" in caplog.text and "secret" not in caplog.text


@pytest.mark.parametrize(
    "failure",
    [
        httpx.Response(429),
        httpx.Response(403),
        httpx.Response(400),
        httpx.ConnectError("down"),
        filled_in("[]"),
    ],
)
def test_the_backup_is_not_asked_for_other_failures(failure):
    sarvam, asked = with_backup(failure, GOOD)
    with pytest.raises(SpeechError):
        asyncio.run(sarvam.fill_in(FORM, "", ""))
    assert "sarvam-backup" not in asked


@pytest.mark.parametrize(
    "backup", [httpx.Response(503), httpx.Response(400), filled_in("{}", "length")]
)
def test_a_backup_that_fails_is_asked_once_and_the_first_reason_stands(backup):
    sarvam, asked = with_backup(httpx.ReadTimeout("slow"), backup)
    with pytest.raises(SpeechError) as error:
        asyncio.run(sarvam.fill_in(FORM, "", ""))
    assert error.value.reason == "timeout"
    assert asked == ["sarvam-105b", "sarvam-105b", "sarvam-backup"]


def test_only_sarvams_own_models_can_be_the_backup():
    assert VoiceSettings(sarvam_backup_model="sarvam-x").sarvam_backup_model == "sarvam-x"
    with pytest.raises(ValueError):
        VoiceSettings(sarvam_backup_model="gemma4")
