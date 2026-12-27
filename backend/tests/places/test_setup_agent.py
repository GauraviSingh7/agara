import json

import httpx

from app.features.places.setup_agent import NAME, set_up


class Agents:
    def __init__(self, listed, unchanged=False):
        self.listed, self.unchanged = listed, unchanged
        self.calls = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content) if request.content else None
        self.calls.append((request.method, request.url.path, body))
        if request.method == "GET":
            return httpx.Response(200, json=self.listed)
        if request.url.path == "/v2/agents":
            return httpx.Response(201, json={"id": "new-1"})
        if self.unchanged and request.url.path.endswith("/versions"):
            return httpx.Response(409, json={"details": [{"reason": "NO_CHANGES"}]})
        return httpx.Response(200, json={})


async def test_makes_the_agent_with_only_the_web_search():
    agents = Agents([{"id": "other", "name": "something else"}])
    assert await set_up("key", httpx.MockTransport(agents.handle)) == "new-1"
    method, path, body = agents.calls[1]
    assert (method, path, body["name"]) == ("POST", "/v2/agents", NAME)
    tools = body["settings"]["builtin_tools"]
    assert [tool for tool, on in tools.items() if on] == ["web_search"]
    assert [call[1] for call in agents.calls[2:]] == [
        "/v2/agents/new-1/versions",
        "/v2/agents/new-1/deploy",
    ]


async def test_updates_the_one_that_is_there():
    agents = Agents({"agents": [{"id": "old-1", "name": NAME}]}, unchanged=True)
    assert await set_up("key", httpx.MockTransport(agents.handle)) == "old-1"
    assert [call[:2] for call in agents.calls[1:]] == [
        ("PUT", "/v1/agents/old-1/instructions"),
        ("PATCH", "/v1/agents/old-1/settings"),
        ("POST", "/v2/agents/old-1/versions"),
        ("POST", "/v2/agents/old-1/deploy"),
    ]
