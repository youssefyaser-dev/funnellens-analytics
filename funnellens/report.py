"""Self-contained HTML report (inline CSS and SVG, no external assets) and text tables."""
from html import escape


def text_table(rows, columns):
    widths = [max(len(c), *(len(str(r[c])) for r in rows)) if rows else len(c) for c in columns]
    line = lambda vals: "  ".join(str(v).ljust(w) for v, w in zip(vals, widths))
    return "\n".join([line(columns), line(["-" * w for w in widths])] + [line([r[c] for c in columns]) for r in rows])


def _pct(x):
    return f"{x * 100:.1f}%"


def _heat(x):
    a = 0.08 + 0.85 * x
    return f"background:rgba(36,87,214,{a:.2f});color:{'#fff' if x > 0.5 else '#1d2433'}"


def html_report(title, summary, funnel_rows, cohort_rows, dau, ttc=None):
    top = funnel_rows[0]["users"] or 1
    bars = "".join(
        f'<div class="fb"><div class="lab">{escape(r["step"])}</div><div class="bar" style="width:{max(2, r["users"] / top * 100):.1f}%">{r["users"]}</div>'
        f'<div class="meta">{_pct(r["of_first"])} of first · {_pct(r["of_previous"])} of previous · {r["dropped"]} dropped</div></div>'
        for r in funnel_rows)
    weeks = len(cohort_rows[0]["retention"]) if cohort_rows else 0
    head = "".join(f"<th>W{w}</th>" for w in range(weeks))
    body = "".join(
        f'<tr><td>{escape(c["cohort"])}</td><td>{c["size"]}</td>' + "".join(f'<td style="{_heat(v)}">{_pct(v)}</td>' for v in c["retention"]) + "</tr>"
        for c in cohort_rows)
    days = list(dau.items())
    mx = max([v for _, v in days] or [1])
    w = 760 / max(1, len(days))
    svg = "".join(f'<rect x="{i * w:.1f}" y="{110 - v / mx * 100:.1f}" width="{max(1, w - 1):.1f}" height="{v / mx * 100:.1f}" fill="#2457d6"><title>{d}: {v}</title></rect>' for i, (d, v) in enumerate(days))
    ev = "".join(f"<tr><td>{escape(k)}</td><td>{v}</td></tr>" for k, v in summary["by_event"].items())
    t = f"<p>Time to convert: {ttc['converted']} users, median {ttc.get('median_hours', '-')} h, p90 {ttc.get('p90_hours', '-')} h.</p>" if ttc else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{escape(title)}</title>
<style>body{{font:15px/1.5 system-ui,sans-serif;background:#f4f6fa;color:#1d2433;margin:0;padding:28px;max-width:960px;margin:auto}}
h1{{font-size:24px}}h2{{font-size:17px;margin-top:28px}}.cards{{display:flex;gap:12px}}.c{{background:#fff;padding:12px 16px;border-radius:10px;flex:1;box-shadow:0 1px 3px #0001}}.c b{{display:block;font-size:22px}}
.fb{{background:#fff;padding:10px 14px;border-radius:10px;margin-bottom:8px;box-shadow:0 1px 3px #0001}}.bar{{background:#2457d6;color:#fff;padding:3px 8px;border-radius:5px;margin:4px 0;font-weight:600}}.meta{{font-size:12px;color:#64708a}}
table{{border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden}}td,th{{padding:6px 10px;text-align:right;border-bottom:1px solid #eef0f5}}th:first-child,td:first-child{{text-align:left}}svg{{background:#fff;border-radius:10px}}</style></head><body>
<h1>{escape(title)}</h1><div class="cards"><div class="c">Events<b>{summary['events']}</b></div><div class="c">Users<b>{summary['users']}</b></div><div class="c">From<b style="font-size:14px">{escape(str(summary['first'] or '-')[:10])}</b></div><div class="c">To<b style="font-size:14px">{escape(str(summary['last'] or '-')[:10])}</b></div></div>
<h2>Funnel</h2>{bars}{t}<h2>Weekly retention</h2><table><tr><th>Cohort</th><th>Users</th>{head}</tr>{body}</table>
<h2>Daily active users</h2><svg width="760" height="120" viewBox="0 0 760 120">{svg}</svg><h2>Events</h2><table>{ev}</table></body></html>"""
