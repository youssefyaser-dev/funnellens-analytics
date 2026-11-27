"""Ordered funnel analysis with an optional conversion window."""
from collections import defaultdict
from datetime import timedelta


def user_timelines(events):
    out = defaultdict(list)
    for e in events:
        out[e.user].append(e)
    return out


def steps_reached(timeline, steps, window_days=None):
    """How many funnel steps one user completed, in order.
    Each step must happen after the previous one (equal timestamps count).
    With a window, the whole funnel must finish within it of the first step."""
    window = timedelta(days=window_days) if window_days else None
    best = 0
    for i, e in enumerate(timeline):
        if e.name != steps[0]:
            continue
        reached, last = 1, e.ts
        for later in timeline[i + 1:]:
            if reached == len(steps):
                break
            if window and later.ts - e.ts > window:
                break
            if later.name == steps[reached]:
                reached += 1
                last = later.ts
        best = max(best, reached)
        if best == len(steps):
            break
    return best


def funnel(events, steps, window_days=None):
    if len(steps) < 2:
        raise ValueError("a funnel needs at least two steps")
    if len(set(steps)) != len(steps):
        raise ValueError("steps must be distinct")
    counts = [0] * len(steps)
    for tl in user_timelines(events).values():
        n = steps_reached(tl, steps, window_days)
        for i in range(n):
            counts[i] += 1
    rows = []
    for i, s in enumerate(steps):
        prev = counts[i - 1] if i else counts[0]
        rows.append({
            "step": s, "users": counts[i],
            "of_first": round(counts[i] / counts[0], 4) if counts[0] else 0.0,
            "of_previous": round(counts[i] / prev, 4) if prev else 0.0,
            "dropped": (prev - counts[i]) if i else 0,
        })
    return rows
