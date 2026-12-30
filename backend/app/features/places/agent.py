"""Asking our managed agent at Sarvam one thing: open a session, send, wait, read, delete.

Logs hold the purpose, time and result of a call. Never what was sent or what came back.
https://docs.sarvam.ai/managed-agents/overview.md
"""

import asyncio
import logging
import time
import uuid
from contextlib import suppress

import httpx

log = logging.getLogger("agara.places")

BASE_URL = "https://chat.sarvamclaw.sarvam.ai"
# The most one search may take, from the first call to the last. It took 30 to 50 seconds.
MOST_SECONDS = 90
_EACH_CALL = 30
_CHECK_EVERY = 1.0
_MOST_TO_FORGET = 10
_STILL_WORKING = ("queued", "in_progress")


class AgentError(Exception):
    """`reason` is a short word for the log."""


def client(api_key: str, transport: httpx.AsyncBaseTransport | None = None) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=BASE_URL,
        headers={"Authorization": f"Bearer {api_key}", "X-Panja-Origin": "managed_agents"},
        timeout=_EACH_CALL,
        transport=transport,
    )


class SarvamAgent:
    def __init__(
        self,
        api_key: str,
        agent_id: str,
        transport: httpx.AsyncBaseTransport | None = None,
        most_seconds: float = MOST_SECONDS,
        check_every: float = _CHECK_EVERY,
    ):
        self._key, self._agent_id, self._transport = api_key, agent_id, transport
        self._most_seconds, self._check_every = most_seconds, check_every

    async def ask(self, text: str) -> dict:
        """The finished answer, as Sarvam gives it. The session is deleted however it ends."""
        started = time.monotonic()
        result = "ok"
        try:
            async with client(self._key, self._transport) as http:
                return await self._in_a_session(http, text)
        except (TimeoutError, httpx.TimeoutException):
            result = "timeout"
        except httpx.HTTPStatusError as error:
            result = f"http_{error.response.status_code}"
        except httpx.HTTPError:
            result = "unreachable"
        except (KeyError, TypeError, ValueError):
            result = "bad_answer"
        except AgentError as error:
            result = str(error)
        except asyncio.CancelledError:
            result = "cancelled"
            raise
        finally:
            ms = round((time.monotonic() - started) * 1000)
            log.info("model_call purpose=find_places ms=%d result=%s", ms, result)
        # Nothing of the error is carried on, as it could repeat what was sent.
        raise AgentError(result)

    async def _in_a_session(self, http: httpx.AsyncClient, text: str) -> dict:
        # Not opened "for an end user", as Sarvam can't delete those.
        session, finished = None, False
        try:
            async with asyncio.timeout(self._most_seconds):
                opened = await http.post("/v1/conversations", json={"agentId": self._agent_id})
                session = _read(opened)["id"]
                answer = await self._ask(http, session, text)
            finished = True
            return answer
        finally:
            if session:
                # Shielded, so that a cancelled search is still deleted.
                await asyncio.shield(self._forget(http, session, finished))

    async def _ask(self, http: httpx.AsyncClient, session: str, text: str) -> dict:
        said = {"id": str(uuid.uuid4()), "role": "user", "parts": [{"type": "text", "text": text}]}
        body = {"id": session, "stream": False, "message": said}
        response = _read(await http.post("/v1/responses", json=body))["responseId"]
        address = f"/v1/conversations/{session}/responses/{response}"
        while (status := _read(await http.get(f"{address}/status"))["status"]) in _STILL_WORKING:
            await asyncio.sleep(self._check_every)
        if status != "completed":
            raise AgentError("not_completed")
        return _read(await http.get(address))

    async def _forget(self, http: httpx.AsyncClient, session: str, finished: bool) -> None:
        """Delete the session, as Sarvam keeps its history until then and our privacy page says
        we ask it not to keep what we send. Failing costs nobody their answer."""
        address = f"/v1/conversations/{session}"
        try:
            async with asyncio.timeout(_MOST_TO_FORGET):
                if not finished:
                    # It may still be at work. Whether or not it stops, we go on to delete.
                    with suppress(httpx.HTTPError):
                        await http.post(f"{address}/stop")
                (await http.delete(address)).raise_for_status()
        except Exception:  # noqa: BLE001
            log.warning("model_call purpose=delete_session result=failed")


def _read(response: httpx.Response) -> dict:
    response.raise_for_status()
    body = response.json()
    if not isinstance(body, dict):
        raise ValueError("not an object")
    return body
