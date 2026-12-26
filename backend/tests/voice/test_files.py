import asyncio
import json
from uuid import UUID

import httpx
import pytest

from app.voice.files import LocalFiles, SupabaseFiles


def test_supabase_storage_calls():
    seen = []

    def handler(request):
        seen.append((request.method, request.url.path, request.headers.get("content-type")))
        if "/sign/" in request.url.path:
            return httpx.Response(200, json={"signedURL": "/object/sign/thoughts/a/v.webm?token=t"})
        return httpx.Response(200, content=b"voice")

    files = SupabaseFiles(
        "https://x.supabase.co/", "service", "thoughts", httpx.MockTransport(handler)
    )

    async def go():
        await files.put("a/v.webm", b"voice")
        return await files.get("a/v.webm"), await files.link("a/v.webm")

    data, link = asyncio.run(go())
    assert data == b"voice"
    assert link == "https://x.supabase.co/storage/v1/object/sign/thoughts/a/v.webm?token=t"
    assert seen[0] == ("POST", "/storage/v1/object/thoughts/a/v.webm", "audio/webm")


def test_local_files_stay_in_their_folder(tmp_path):
    with pytest.raises(ValueError):
        asyncio.run(LocalFiles(tmp_path / "files").get("../secret.jpg"))


ONE, NEXT = (f"{UUID(int=1)}/{UUID(int=number)}" for number in (2, 3))


def test_a_folder_is_deleted_and_the_ones_next_to_it_stay(tmp_path):
    async def go():
        files = LocalFiles(tmp_path)
        for path in (f"{ONE}/voice.webm", f"{ONE}/aloud-1.mp3", f"{NEXT}/voice.webm"):
            await files.put(path, b"x")
        await files.delete_folder(ONE)
        await files.delete_folder(ONE)
        return [p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*") if p.is_file()]

    assert asyncio.run(go()) == [f"{NEXT}/voice.webm"]


@pytest.mark.parametrize("folder", ["", ".", str(UUID(int=1)), f"{ONE}/..", f"../{ONE}"])
def test_only_the_folder_of_one_thought_can_be_deleted(tmp_path, monkeypatch, folder):
    # Deleting is switched off here, so that a mistake in the check could not delete anything.
    deleted = []
    monkeypatch.setattr("app.voice.files.shutil.rmtree", deleted.append)
    supabase = SupabaseFiles(
        "https://x.test", "key", "thoughts", httpx.MockTransport(deleted.append)
    )
    for files in (LocalFiles(tmp_path), supabase):
        with pytest.raises(ValueError):
            asyncio.run(files.delete_folder(folder))
    assert deleted == []


def test_supabase_deletes_exactly_what_is_in_the_folder():
    calls = []

    def supabase(request):
        calls.append((request.method, request.url.path, json.loads(request.content)))
        names = [{"name": "voice.webm"}, {"name": "aloud-1.mp3"}]
        return httpx.Response(200, json=names if "/list/" in request.url.path else [])

    async def go():
        files = SupabaseFiles("https://x.test", "key", "thoughts", httpx.MockTransport(supabase))
        await files.delete_folder(ONE)
        await files.close()

    asyncio.run(go())
    paths = [f"{ONE}/voice.webm", f"{ONE}/aloud-1.mp3"]
    assert calls == [
        ("POST", "/storage/v1/object/list/thoughts", {"prefix": ONE, "limit": 100}),
        ("DELETE", "/storage/v1/object/thoughts", {"prefixes": paths}),
    ]
