"""How Sarvam translates family messages: `uv run python -m app.voice.check_translations ta`.

Translates the sentences in tests/translation and writes a sheet for someone who reads that
language to mark. It makes paid calls, a few rupees for one language.
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

from .languages import NAMES, normalise
from .queue import CALLS_A_MINUTE, MINUTE
from .sarvam import Sarvam, SpeechError
from .settings import get_voice_settings

# Not in tests/phrases: check_phrases reads every file there as sentences to be understood.
SENTENCES = Path(__file__).resolve().parents[2] / "tests" / "translation" / "sentences.json"


def cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


# This far apart stays under the limit a minute. Faster, and the last few are turned away as busy.
SECONDS_APART = MINUTE / CALLS_A_MINUTE["translate"]


async def write_sheet(sarvam: Sarvam, target: str, out: Path, apart: float = SECONDS_APART) -> int:
    """Translates every sentence into `target`. Returns how many could not be translated."""
    rows, failed = [], 0
    for number, sentence in enumerate(json.loads(SENTENCES.read_text(encoding="utf-8")), 1):
        try:
            translated = (await sarvam.translate(sentence["said"], "en-IN", target)).text
        except SpeechError as error:
            translated, failed = f"(failed: {error.reason})", failed + 1
        await asyncio.sleep(apart)
        rows.append(
            f"| {number} | {sentence['about']} | {cell(sentence['said'])} | {cell(translated)} | |"
        )
    heading = f"# Sarvam's translations into {NAMES[target]} ({target})"
    how = (
        "In the last column write OK if it means the same and sounds like something said at home, "
        "with respect for a grandparent. Otherwise write what is wrong, or better words."
    )
    table = "| # | About | English | Sarvam | OK or better words |\n|---|---|---|---|---|"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n\n".join([heading, how, "\n".join([table, *rows])]) + "\n", encoding="utf-8")
    return failed


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("language", help="such as ta, te or bn-IN")
    target = normalise(parser.parse_args().language)
    if target in (None, "en-IN"):
        print(f"Choose one of: {', '.join(code for code in NAMES if code != 'en-IN')}")
        return 1
    settings = get_voice_settings()
    if not settings.sarvam_api_key:
        print("SARVAM_API_KEY is empty. Copy .env.example to .env and add your key.")
        return 1
    out = Path(settings.local_files_dir).parent / f"translate-check-{target}.md"
    sarvam = Sarvam(settings.sarvam_api_key.get_secret_value(), settings.sarvam_base_url)
    try:
        failed = await write_sheet(sarvam, target, out)
    finally:
        await sarvam.close()
    print(f"{out}  ({failed} failed)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
