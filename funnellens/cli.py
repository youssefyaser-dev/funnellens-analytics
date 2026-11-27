import argparse
import json
import sys

from . import __version__
from .cohorts import retention
from .events import EventError, load_events
from .funnel import funnel
from .report import html_report, text_table
from .sample import STEPS, generate
from .stats import daily_active, summary, time_to_convert


def _steps(s):
    return [x.strip() for x in s.split(",") if x.strip()]


def main(argv=None):
    p = argparse.ArgumentParser(prog="funnellens", description="Funnels, cohorts and retention from a CSV of events.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("sample", help="write a synthetic events file")
    g.add_argument("out"); g.add_argument("--users", type=int, default=600); g.add_argument("--seed", type=int, default=7)
    for name in ("summary", "funnel", "retention", "report"):
        c = sub.add_parser(name)
        c.add_argument("csv"); c.add_argument("--strict", action="store_true", help="fail on the first bad row")
        c.add_argument("--json", action="store_true")
        if name in ("funnel", "report"):
            c.add_argument("--steps", default=",".join(STEPS)); c.add_argument("--window-days", type=int)
        if name in ("retention", "report"):
            c.add_argument("--start", default="signup"); c.add_argument("--weeks", type=int, default=8)
            c.add_argument("--returns", default="", help="comma list of events that count as a return")
        if name == "report":
            c.add_argument("--out", default="report.html"); c.add_argument("--title", default="Product analytics")
    a = p.parse_args(argv)
    try:
        if a.cmd == "sample":
            print(f"wrote {generate(a.out, a.users, seed=a.seed)} events to {a.out}")
            return 0
        events, problems = load_events(a.csv, a.strict)
        for pr in problems[:5]:
            print("skipped", pr, file=sys.stderr)
        if len(problems) > 5:
            print(f"... and {len(problems) - 5} more skipped rows", file=sys.stderr)
        out = None
        if a.cmd == "summary":
            out = summary(events)
            print(json.dumps(out, indent=2) if a.json else "\n".join(f"{k}: {v}" for k, v in out.items()))
        elif a.cmd == "funnel":
            out = funnel(events, _steps(a.steps), a.window_days)
            print(json.dumps(out, indent=2) if a.json else text_table(out, ["step", "users", "of_first", "of_previous", "dropped"]))
        elif a.cmd == "retention":
            out = retention(events, a.start, a.weeks, set(_steps(a.returns)) or None)
            if a.json:
                print(json.dumps(out, indent=2))
            else:
                for r in out:
                    print(r["cohort"], f'{r["size"]:>5}', " ".join(f"{v * 100:5.1f}" for v in r["retention"]))
        elif a.cmd == "report":
            steps = _steps(a.steps)
            html = html_report(a.title, summary(events), funnel(events, steps, a.window_days),
                               retention(events, a.start, a.weeks, set(_steps(a.returns)) or None),
                               daily_active(events), time_to_convert(events, steps[0], steps[-1]))
            with open(a.out, "w", encoding="utf-8") as fh:
                fh.write(html)
            print(f"wrote {a.out}")
        return 0
    except (EventError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
