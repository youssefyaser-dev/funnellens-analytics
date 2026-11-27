"""Event loading and validation. Input is a CSV with user_id, event, timestamp (ISO 8601)."""
import csv
from dataclasses import dataclass
from datetime import datetime, timezone


class EventError(ValueError):
    pass


@dataclass(frozen=True, order=True)
class Event:
    ts: datetime
    user: str
    name: str


def parse_ts(value: str) -> datetime:
    value = value.strip()
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    try:
        ts = datetime.fromisoformat(value)
    except ValueError as exc:
        raise EventError(f"bad timestamp: {value!r}") from exc
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return ts.astimezone(timezone.utc)


def load_events(path, strict=False):
    """Return (events sorted by time, list of problems). In strict mode the first problem raises."""
    events, problems = [], []
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        missing = {"user_id", "event", "timestamp"} - set(reader.fieldnames or [])
        if missing:
            raise EventError(f"missing columns: {', '.join(sorted(missing))}")
        for line, row in enumerate(reader, start=2):
            try:
                user = (row["user_id"] or "").strip()
                name = (row["event"] or "").strip()
                if not user or not name:
                    raise EventError("empty user_id or event")
                events.append(Event(parse_ts(row["timestamp"] or ""), user, name))
            except EventError as exc:
                if strict:
                    raise EventError(f"line {line}: {exc}") from exc
                problems.append(f"line {line}: {exc}")
    events.sort()
    return events, problems
