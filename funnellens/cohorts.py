"""Weekly signup cohorts and retention."""
from collections import defaultdict
from datetime import timedelta
from .funnel import user_timelines


def week_start(ts):
    d = ts.date()
    return d - timedelta(days=d.weekday())


def retention(events, start_event, weeks=6, return_events=None):
    """Cohort users by the week of their first `start_event`. A user is retained in
    week N if they did any event (or one of `return_events`) in the N-th week after
    their start week. Week 0 is the start week itself."""
    cohorts = defaultdict(set)
    active = defaultdict(lambda: defaultdict(set))  # cohort -> week offset -> users
    for user, tl in user_timelines(events).items():
        first = next((e for e in tl if e.name == start_event), None)
        if first is None:
            continue
        c = week_start(first.ts)
        cohorts[c].add(user)
        for e in tl:
            if e.ts < first.ts:
                continue
            if return_events and e.name not in return_events:
                continue
            offset = (week_start(e.ts) - c).days // 7
            if 0 <= offset <= weeks:
                active[c][offset].add(user)
    rows = []
    for c in sorted(cohorts):
        size = len(cohorts[c])
        rows.append({
            "cohort": c.isoformat(), "size": size,
            "retention": [round(len(active[c][w]) / size, 4) for w in range(weeks + 1)],
        })
    return rows
