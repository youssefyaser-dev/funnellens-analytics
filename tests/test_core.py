import csv, json
from datetime import datetime, timezone
import pytest
from funnellens.events import Event, EventError, load_events, parse_ts
from funnellens.funnel import funnel, steps_reached
from funnellens.cohorts import retention, week_start
from funnellens.stats import daily_active, summary, time_to_convert
from funnellens.report import html_report, text_table
from funnellens.sample import generate
from funnellens.cli import main


def ev(user, name, ts):
    return Event(parse_ts(ts), user, name)


def write(path, rows):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["user_id", "event", "timestamp"]); w.writerows(rows)
    return str(path)


def test_parse_ts_variants():
    assert parse_ts("2026-01-05T10:00:00Z") == datetime(2026, 1, 5, 10, tzinfo=timezone.utc)
    assert parse_ts("2026-01-05T12:00:00+02:00") == datetime(2026, 1, 5, 10, tzinfo=timezone.utc)
    assert parse_ts("2026-01-05").hour == 0
    with pytest.raises(EventError):
        parse_ts("yesterday")


def test_load_skips_bad_rows_and_sorts(tmp_path):
    p = write(tmp_path / "e.csv", [("a", "x", "2026-01-02T00:00:00Z"), ("", "x", "2026-01-01T00:00:00Z"), ("b", "y", "nope"), ("b", "y", "2026-01-01T00:00:00Z")])
    events, problems = load_events(p)
    assert [e.user for e in events] == ["b", "a"]
    assert len(problems) == 2 and problems[0].startswith("line 3")
    with pytest.raises(EventError, match="line 3"):
        load_events(p, strict=True)


def test_load_requires_columns(tmp_path):
    p = tmp_path / "e.csv"; p.write_text("a,b\n1,2\n")
    with pytest.raises(EventError, match="missing columns"):
        load_events(str(p))


def test_steps_must_be_in_order():
    tl = [ev("u", "b", "2026-01-01T00:00:00Z"), ev("u", "a", "2026-01-02T00:00:00Z"), ev("u", "b", "2026-01-03T00:00:00Z")]
    assert steps_reached(tl, ["a", "b"]) == 2
    assert steps_reached(tl[:1], ["a", "b"]) == 0
    assert steps_reached([ev("u", "b", "2026-01-01"), ev("u", "a", "2026-01-02")], ["a", "b"]) == 1


def test_window_limits_conversion_and_retries_from_later_start():
    tl = [ev("u", "a", "2026-01-01"), ev("u", "b", "2026-01-20"), ev("u", "a", "2026-02-01"), ev("u", "b", "2026-02-02")]
    assert steps_reached(tl, ["a", "b"], window_days=3) == 2   # second attempt fits
    assert steps_reached(tl[:2], ["a", "b"], window_days=3) == 1
    assert steps_reached(tl[:2], ["a", "b"]) == 2


def test_funnel_counts_and_rates():
    events = [ev("1", "v", "2026-01-01"), ev("1", "s", "2026-01-02"), ev("1", "p", "2026-01-03"),
              ev("2", "v", "2026-01-01"), ev("2", "s", "2026-01-02"), ev("3", "v", "2026-01-01"), ev("4", "s", "2026-01-01")]
    rows = funnel(events, ["v", "s", "p"])
    assert [r["users"] for r in rows] == [3, 2, 1]
    assert rows[1]["of_first"] == 0.6667 and rows[2]["of_previous"] == 0.5 and rows[2]["dropped"] == 1


def test_funnel_validation_and_empty():
    with pytest.raises(ValueError): funnel([], ["a"])
    with pytest.raises(ValueError): funnel([], ["a", "a"])
    assert [r["users"] for r in funnel([], ["a", "b"])] == [0, 0]


def test_week_start_is_monday():
    assert week_start(parse_ts("2026-03-08T23:00:00Z")).isoformat() == "2026-03-02"
    assert week_start(parse_ts("2026-03-09T00:00:00Z")).isoformat() == "2026-03-09"


def test_retention_by_week():
    events = [ev("a", "signup", "2026-03-02"), ev("a", "open", "2026-03-10"), ev("a", "open", "2026-03-24"),
              ev("b", "signup", "2026-03-03"), ev("c", "signup", "2026-03-10"), ev("c", "open", "2026-03-11")]
    rows = retention(events, "signup", weeks=3)
    assert rows[0] == {"cohort": "2026-03-02", "size": 2, "retention": [1.0, 0.5, 0.0, 0.5]}
    assert rows[1]["cohort"] == "2026-03-09" and rows[1]["retention"][0] == 1.0


def test_retention_return_events_and_ignores_events_before_start():
    events = [ev("a", "open", "2026-02-20"), ev("a", "signup", "2026-03-02"), ev("a", "open", "2026-03-09"), ev("a", "ping", "2026-03-16")]
    assert retention(events, "signup", weeks=2, return_events={"open"})[0]["retention"] == [0.0, 1.0, 0.0]
    assert retention(events, "signup", weeks=2)[0]["retention"] == [1.0, 1.0, 1.0]


def test_time_to_convert_and_summary():
    events = [ev("a", "s", "2026-01-01T00:00:00Z"), ev("a", "p", "2026-01-01T10:00:00Z"), ev("b", "s", "2026-01-01T00:00:00Z"), ev("b", "p", "2026-01-02T00:00:00Z"), ev("c", "s", "2026-01-01")]
    assert time_to_convert(events, "s", "p") == {"converted": 2, "median_hours": 17.0, "p90_hours": 24.0}
    assert time_to_convert([], "s", "p") == {"converted": 0}
    s = summary(sorted(events))
    assert s["users"] == 3 and s["by_event"]["s"] == 3
    assert daily_active(events) == {"2026-01-01": 3, "2026-01-02": 1}


def test_report_escapes_and_is_self_contained():
    events = [ev("a", "<b>", "2026-03-02"), ev("a", "x", "2026-03-03")]
    html = html_report("T <script>", summary(events), funnel(events, ["<b>", "x"]), retention(events, "<b>", 2), daily_active(events))
    assert "<title>T <script>" not in html and "&lt;script&gt;" in html and "&lt;b&gt;" in html
    assert "<script src" not in html and "<img" not in html


def test_text_table_aligns():
    out = text_table([{"a": 1, "b": "xx"}, {"a": 100, "b": "y"}], ["a", "b"])
    assert out.splitlines()[0].startswith("a  ") and len(out.splitlines()) == 4


def test_sample_is_deterministic_and_plausible(tmp_path):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    assert generate(str(a), 100, seed=1) == generate(str(b), 100, seed=1)
    assert a.read_text() == b.read_text()
    events, problems = load_events(str(a))
    assert not problems and len({e.user for e in events}) == 100


def test_cli_end_to_end(tmp_path, capsys):
    p = str(tmp_path / "e.csv")
    assert main(["sample", p, "--users", "80"]) == 0
    assert main(["funnel", p, "--json"]) == 0
    rows = json.loads(capsys.readouterr().out.split("\n", 1)[1])
    assert rows[0]["step"] == "visit"
    out = str(tmp_path / "r.html")
    assert main(["report", p, "--out", out, "--returns", "session"]) == 0
    assert "Weekly retention" in open(out).read()
    assert main(["summary", p]) == 0


def test_cli_errors(tmp_path, capsys):
    assert main(["summary", str(tmp_path / "missing.csv")]) == 2
    bad = tmp_path / "bad.csv"; bad.write_text("x,y\n")
    assert main(["summary", str(bad)]) == 2
    assert main(["funnel", write(tmp_path / "ok.csv", [("a", "v", "2026-01-01")]), "--steps", "v"]) == 2
