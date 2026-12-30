"""The sheet of Sarvam's translations, made here with a stand-in: no paid calls."""

from app.voice.check_translations import SENTENCES, write_sheet
from app.voice.sarvam import SpeechError, Translated


class StandIn:
    async def translate(self, text, source, target):
        if text == "Have you eaten?":
            raise SpeechError("busy")
        return Translated(f"[{target}] a | b", source)


async def test_every_sentence_is_on_the_sheet_and_a_failure_shows(tmp_path):
    out = tmp_path / "sheet.md"
    assert await write_sheet(StandIn(), "ta-IN", out, apart=0) == 1
    sheet = out.read_text(encoding="utf-8")
    assert sheet.count("\n| ") == 61  # the headings and 60 sentences
    assert "(failed: busy)" in sheet and "[ta-IN] a \\| b" in sheet


def test_the_sentences_are_not_read_as_phrases_to_understand():
    assert SENTENCES.parent.name != "phrases"
