# FunnelLens

Funnel, cohort and retention analysis from a plain CSV of events. Pure Python standard library, no dependencies. Produces terminal tables, JSON, or a single self-contained HTML report.

![Report, dark](docs/screenshots/report-dark.png)
![Report, light](docs/screenshots/report-light.png)

## Input

A CSV with three columns: `user_id`, `event`, `timestamp` (ISO 8601; `Z` and offsets are accepted, naive times are treated as UTC). Bad rows are skipped and reported on stderr, or fail the run with `--strict`.

## Commands

```bash
python -m funnellens sample sample/events.csv            # synthetic data to try it with
python -m funnellens summary sample/events.csv
python -m funnellens funnel sample/events.csv --steps visit,signup,activate,purchase --window-days 14
python -m funnellens retention sample/events.csv --start signup --weeks 8 --returns session,purchase
python -m funnellens report sample/events.csv --out report.html --title "Product analytics"
```

Add `--json` to `summary`, `funnel` and `retention` for machine-readable output. After `pip install .` the command is `funnellens`.

Example funnel output on the sample data:

```
step      users  of_first  of_previous  dropped
--------  -----  --------  -----------  -------
visit     600    1.0       1.0          0
signup    332    0.5533    0.5533       268
activate  199    0.3317    0.5994       133
purchase  74     0.1233    0.3719       125
```

## How it counts

- **Funnel**: steps must happen in order for each user. A user who restarts the funnel later is credited with their best attempt. With `--window-days`, all steps must finish within that window of the first step.
- **Retention**: users are grouped into weekly cohorts (weeks start Monday, UTC) by their first start event. Week N is retained if the user did any event, or one of `--returns`, N weeks after their cohort week.
- **Time to convert**: median and 90th percentile hours from the first start step to the first goal step after it.

## Tests

```bash
pip install pytest
python -m pytest
```

The tests cover parsing, ordering and window rules, cohort edges (Monday boundaries, events before the start event), report escaping and the CLI.
The sample data is synthetic and generated from a fixed seed.
