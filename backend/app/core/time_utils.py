from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo


def now(tz: ZoneInfo) -> datetime:
    return datetime.now(tz)


def is_quiet(moment: datetime, start: time, end: time) -> bool:
    """True when `moment`'s own clock time is inside [start, end). The window may wrap
    midnight (22:00 -> 08:00). The same start and end means no quiet hours at all."""
    t = moment.timetz().replace(tzinfo=None)
    if start <= end:
        return start <= t < end
    return t >= start or t < end


def floor_to_quarter(moment: datetime) -> datetime:
    minute = (moment.minute // 15) * 15
    return moment.replace(minute=minute, second=0, microsecond=0)


def iso(moment: datetime) -> str:
    return moment.isoformat()


def parse_iso(s: str) -> datetime:
    return datetime.fromisoformat(s)


def day_bounds(moment: datetime) -> tuple[datetime, datetime]:
    start = datetime.combine(moment.date(), time.min, tzinfo=moment.tzinfo)
    end = start + timedelta(days=1)
    return start, end
