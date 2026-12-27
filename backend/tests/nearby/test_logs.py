"""Nothing about areas, cells or who pressed reaches a log."""

import logging

from .conftest import FAR, HERE, NEAR, OM, OM_TO_RIYA, RIYA, RIYA_TO_OM


def test_nothing_is_logged_about_a_press(both, caplog, monkeypatch):
    caplog.set_level(logging.DEBUG)

    both.on()
    both.press(OM, area="indiranagar")
    both.press(RIYA, cell=HERE)
    both.stop(OM)
    both.clock.pass_(days=1)
    both.press(OM, cell=NEAR)
    both.press(RIYA, cell=HERE)

    async def broken(*_):
        raise RuntimeError(f"failing row: {OM} {HERE} {FAR} indiranagar")

    both.clock.pass_(days=7)
    monkeypatch.setattr(both.nearby.store, "press", broken)
    both.press(OM, cell=FAR)

    # httpx is the test's own side of the call, and not the server.
    logged = "\n".join(
        logging.Formatter().format(r) for r in caplog.records if not r.name.startswith("httpx")
    )
    assert "a press failed: RuntimeError" in logged
    for secret in (HERE, NEAR, FAR, "indiranagar", OM, RIYA, OM_TO_RIYA, RIYA_TO_OM):
        assert str(secret) not in logged


def test_the_request_log_leaves_nearby_out(both):
    log = logging.getLogger("uvicorn.access")

    def kept(path):
        line = '%s - "%s %s HTTP/%s" %d'
        args = ("10.0.0.1:5", "POST", path, "1.1", 200)
        return bool(log.filter(log.makeRecord(log.name, logging.INFO, "", 0, line, args, None)))

    assert not kept(f"/v1/nearby/{RIYA_TO_OM}/press")
    assert kept("/v1/chat/messages")
