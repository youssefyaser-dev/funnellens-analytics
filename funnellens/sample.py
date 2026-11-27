"""Deterministic synthetic event generator, for demos and tests."""
import csv
import random
from datetime import datetime, timedelta, timezone

STEPS = ["visit", "signup", "activate", "purchase"]


def generate(path, users=600, days=70, seed=7):
    rnd = random.Random(seed)
    start = datetime(2026, 3, 2, tzinfo=timezone.utc)
    rows = []
    for u in range(users):
        t = start + timedelta(days=rnd.randrange(days), hours=rnd.randrange(24), minutes=rnd.randrange(60))
        uid = f"u{u:04d}"
        rows.append((uid, "visit", t))
        if rnd.random() < 0.55:
            t += timedelta(minutes=rnd.randrange(1, 90))
            rows.append((uid, "signup", t))
            if rnd.random() < 0.6:
                t += timedelta(hours=rnd.randrange(1, 48))
                rows.append((uid, "activate", t))
                for _ in range(rnd.randrange(0, 12)):  # returning sessions decay over time
                    gap = int(rnd.expovariate(1 / 9))
                    if rnd.random() < 0.82 ** (gap / 7 + 1):
                        rows.append((uid, "session", t + timedelta(days=gap, hours=rnd.randrange(24))))
                if rnd.random() < 0.35:
                    rows.append((uid, "purchase", t + timedelta(days=rnd.randrange(0, 20), hours=rnd.randrange(24))))
    rows = [r for r in rows if r[2] < start + timedelta(days=days + 21)]
    rnd.shuffle(rows)
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["user_id", "event", "timestamp"])
        for uid, ev, t in rows:
            w.writerow([uid, ev, t.isoformat().replace("+00:00", "Z")])
    return len(rows)
