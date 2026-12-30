"""A Sarvam that answers from the test, over the same HTTP calls. Nothing leaves the computer."""

import inspect
import json
from uuid import uuid4

import httpx

from app.features.places.agent import SarvamAgent
from app.features.places.finder import Finder

_SESSIONS = "/v1/conversations"


def found(*places: dict) -> dict:
    """An answer in which each place is named, with its quotes, by a search result of its own.

    A place is its `name`, `area` and `kind`, and any of the quotes, such as `hours_quote`.
    """
    results, listed = [], []
    for place in places:
        url = f"https://www.example.org/{uuid4().hex[:8]}"
        quotes = [value for key, value in place.items() if key.endswith("_quote")]
        line = ". ".join([f"{place['name']} in {place['area']}", *quotes])
        results.append({"title": place["name"], "url": url, "highlights": [line]})
        listed.append({"source_url": url} | place)
    search = {
        "type": "dynamic-tool",
        "toolName": "web_search",
        "input": {"query": "places"},
        "output": {"results": results},
    }
    return {
        "status": "completed",
        "output": [{"role": "assistant", "parts": [search]}],
        "structuredOutput": {"places": listed},
    }


class FakeSarvam:
    def __init__(self, answer: dict | None = None):
        self.answer = answer or found()
        self.asked: list[str] = []
        self.deleted: list[str] = []
        self.calls: list[str] = []
        # What the status says, call after call. The last one stays.
        self.statuses = ["completed"]
        # Run while the search is going on, to change things meanwhile.
        self.meanwhile = None
        # Paths ending in one of these answer 500.
        self.broken: set[str] = set()
        self._sessions = 0

    async def handle(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        self.calls.append(f"{request.method} {path}")
        if any(path.endswith(end) for end in self.broken):
            return httpx.Response(500, json={"error": {"message": "secret details"}})
        if request.method == "DELETE":
            self.deleted.append(path.rsplit("/", 1)[1])
            return httpx.Response(200, json={})
        if path == _SESSIONS:
            self._sessions += 1
            return httpx.Response(200, json={"id": f"session-{self._sessions}"})
        if path == "/v1/responses":
            self.asked.append(json.loads(request.content)["message"]["parts"][0]["text"])
            return httpx.Response(200, json={"responseId": "response-1"})
        if path.endswith("/status"):
            status = self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]
            return httpx.Response(200, json={"status": status})
        if path.endswith("/stop"):
            return httpx.Response(200, json={})
        if self.meanwhile:
            done = self.meanwhile()
            if inspect.isawaitable(done):
                await done
        return httpx.Response(200, json=self.answer)

    def agent(self, **options) -> SarvamAgent:
        transport = httpx.MockTransport(self.handle)
        return SarvamAgent("test-key", "agent-1", transport, **{"check_every": 0} | options)

    def finder(self, limit=None) -> Finder:
        return Finder(self.agent(), limit)
