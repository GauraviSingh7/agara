"""Keeps nearby out of the server's own log of requests, which would say who pressed and when."""

import logging

PREFIX = "/v1/nearby"


class _LeaveOut(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args if isinstance(record.args, tuple) else ()
        return not any(isinstance(arg, str) and arg.startswith(PREFIX) for arg in args)


def install_log_filter() -> None:
    access_log = logging.getLogger("uvicorn.access")
    if not any(isinstance(existing, _LeaveOut) for existing in access_log.filters):
        access_log.addFilter(_LeaveOut())
