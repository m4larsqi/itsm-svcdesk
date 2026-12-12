# ai-generated: 100% - Codex implemented the published SLA clock rules
import re
from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

WARSAW = ZoneInfo("Europe/Warsaw")
OPENING = time(8)
CLOSING = time(16)
RFC3339 = re.compile(
    r"\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[Zz]|[+-](?:[01]\d|2[0-3]):[0-5]\d)",
    re.ASCII,
)
TARGETS = {
    "P1": (timedelta(minutes=15), timedelta(hours=4)),
    "P2": (timedelta(hours=1), timedelta(hours=8)),
    "P3": (timedelta(hours=4), timedelta(hours=24)),
    "P4": (timedelta(hours=8), timedelta(hours=72)),
}


def parse_instant(value: str) -> datetime:
    if RFC3339.fullmatch(value) is None:
        raise ValueError("An RFC 3339 instant with an explicit offset is required")
    return datetime.fromisoformat(value.upper()).astimezone(UTC)


def utc_text(instant: datetime) -> str:
    return instant.astimezone(UTC).isoformat().replace("+00:00", "Z")


def in_business_window(instant: datetime) -> bool:
    local = instant.astimezone(WARSAW)
    return local.weekday() < 5 and OPENING <= local.time() < CLOSING


def add_business_time(instant: datetime, remaining: timedelta) -> datetime:
    local = instant.astimezone(WARSAW)
    day = local.date()
    while True:
        if day.weekday() < 5:
            opening = datetime.combine(day, OPENING, WARSAW)
            closing = datetime.combine(day, CLOSING, WARSAW)
            start = max(local, opening)
            if start < closing:
                available = closing - start
                if remaining <= available:
                    return (start + remaining).astimezone(UTC)
                remaining -= available
        day += timedelta(days=1)


def deadlines(priority: str, created: datetime) -> dict[str, str]:
    ack, resolve = TARGETS[priority]
    if priority == "P1":
        return {"ack_due_at": utc_text(created + ack), "resolve_due_at": utc_text(created + resolve)}
    return {
        "ack_due_at": utc_text(add_business_time(created, ack)),
        "resolve_due_at": utc_text(add_business_time(created, resolve)),
    }


def breached(event: str | None, due: str, now: datetime) -> bool:
    return (parse_instant(event) if event else now) > parse_instant(due)
