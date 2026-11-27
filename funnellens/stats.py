"""Event counts, active users and time-to-convert."""
from collections import Counter
from statistics import median
from .funnel import user_timelines


def summary(events):
    users = {e.user for e in events}
    return {
        "events": len(events), "users": len(users),
        "first": events[0].ts.isoformat() if events else None,
        "last": events[-1].ts.isoformat() if events else None,
        "by_event": dict(Counter(e.name for e in events).most_common()),
    }


def daily_active(events):
    days = {}
    for e in events:
        days.setdefault(e.ts.date().isoformat(), set()).add(e.user)
    return {d: len(u) for d, u in sorted(days.items())}


def time_to_convert(events, start, goal):
    """Hours from a user's first `start` to their first `goal` after it."""
    hours = []
    for tl in user_timelines(events).values():
        s = next((e for e in tl if e.name == start), None)
        if not s:
            continue
        g = next((e for e in tl if e.name == goal and e.ts >= s.ts), None)
        if g:
            hours.append((g.ts - s.ts).total_seconds() / 3600)
    if not hours:
        return {"converted": 0}
    hours.sort()
    p90 = hours[min(len(hours) - 1, int(0.9 * len(hours)))]
    return {"converted": len(hours), "median_hours": round(median(hours), 2), "p90_hours": round(p90, 2)}
