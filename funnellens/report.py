"""Self-contained HTML report (inline CSS and SVG, one optional font link) and text tables."""
from html import escape


def text_table(rows, columns):
    widths = [max(len(c), *(len(str(r[c])) for r in rows)) if rows else len(c) for c in columns]
    line = lambda vals: "  ".join(str(v).ljust(w) for v, w in zip(vals, widths))
    return "\n".join([line(columns), line(["-" * w for w in widths])] + [line([r[c] for c in columns]) for r in rows])


def _pct(x):
    return f"{x * 100:.1f}%"


def _heat(x):
    return f"background:color-mix(in srgb,var(--p) {int(8 + 82 * x)}%,transparent);color:{'#fff' if x > 0.55 else 'var(--ink)'}"


CSS = """
:root{--bg:#f6f4fb;--card:#fff;--ink:#1a1530;--mut:#6f6a8a;--line:#e8e4f4;--p:#7c3aed;--m:#d946ef;--c:#06b6d4;--sh:0 12px 32px -16px rgba(124,58,237,.35)}
:root[data-theme=dark]{--bg:#0e0a1c;--card:#171230;--ink:#f1edff;--mut:#9a93bd;--line:#2a2350;--p:#a78bfa;--m:#f0abfc;--c:#22d3ee;--sh:0 12px 32px -16px #000a}
*{box-sizing:border-box}body{margin:0;font:15px/1.5 'Outfit',system-ui,sans-serif;background:var(--bg);color:var(--ink);background-image:radial-gradient(50% 30% at 85% -5%,color-mix(in srgb,var(--m) 25%,transparent),transparent),radial-gradient(40% 30% at 0 0,color-mix(in srgb,var(--p) 22%,transparent),transparent);background-attachment:fixed}
.wrap{max-width:1040px;margin:0 auto;padding:34px 22px 64px}header{display:flex;justify-content:space-between;align-items:center;margin-bottom:26px}
.brand{display:flex;gap:12px;align-items:center}.brand i{width:42px;height:42px;border-radius:13px;background:linear-gradient(135deg,var(--p),var(--m));display:grid;place-items:center;color:#fff;font-style:normal;font-weight:700;box-shadow:0 8px 20px -6px var(--p)}
h1{font-size:28px;margin:0;letter-spacing:-.03em;font-weight:700}.sub{color:var(--mut);font-size:13px}
h2{font-size:12px;text-transform:uppercase;letter-spacing:.14em;color:var(--mut);margin:34px 0 12px;font-weight:600}
button{border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:12px;padding:8px 14px;font:inherit;cursor:pointer;transition:.15s}button:hover{border-color:var(--p);transform:translateY(-1px)}
.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}.c{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:16px 18px;box-shadow:var(--sh)}.c span{font-size:12px;color:var(--mut);text-transform:uppercase;letter-spacing:.08em}.c b{display:block;font-size:30px;letter-spacing:-.03em;margin-top:2px;background:linear-gradient(90deg,var(--p),var(--m));-webkit-background-clip:text;background-clip:text;color:transparent}.c b.s{font-size:16px;margin-top:10px}
.panel{background:var(--card);border:1px solid var(--line);border-radius:22px;padding:22px;box-shadow:var(--sh)}
.funnel{display:grid;gap:6px}.fs{display:grid;grid-template-columns:150px 1fr 190px;gap:16px;align-items:center}.lab{font-weight:600;text-align:right}
.track{height:46px;display:flex;justify-content:center;background:color-mix(in srgb,var(--line) 55%,transparent);border-radius:12px;overflow:hidden}.bar{height:100%;display:grid;place-items:center;color:#fff;font-weight:700;border-radius:12px;background:linear-gradient(90deg,var(--p),var(--m));min-width:44px;box-shadow:0 6px 18px -6px var(--p)}
.meta{font-size:12.5px;color:var(--mut);line-height:1.3}.meta b{color:var(--ink)}.drop{color:#ef4444}
table{border-collapse:separate;border-spacing:3px;width:100%}td,th{padding:8px 10px;text-align:center;font-variant-numeric:tabular-nums;border-radius:8px;font-size:13.5px}th{color:var(--mut);font-weight:600;font-size:12px}th:first-child,td:first-child{text-align:left}td:first-child,td:nth-child(2){color:var(--mut)}
.evt td{text-align:left;border-bottom:1px solid var(--line);border-radius:0}.evt td:last-child{text-align:right;font-weight:600;color:var(--ink)}
svg{width:100%;height:auto;display:block}.note{color:var(--mut);font-size:13px;margin:12px 2px 0}
@media(max-width:760px){.cards{grid-template-columns:1fr 1fr}.fs{grid-template-columns:1fr}.lab{text-align:left}}
"""


def html_report(title, summary, funnel_rows, cohort_rows, dau, ttc=None):
    top = funnel_rows[0]["users"] or 1
    steps = "".join(
        f'<div class="fs"><div class="lab">{escape(r["step"])}</div><div class="track"><div class="bar" style="width:{max(4, r["users"] / top * 100):.1f}%">{r["users"]}</div></div>'
        f'<div class="meta"><b>{_pct(r["of_first"])}</b> of first &middot; {_pct(r["of_previous"])} of previous<br><span class="drop">{r["dropped"]} dropped</span></div></div>'
        for r in funnel_rows)
    weeks = len(cohort_rows[0]["retention"]) if cohort_rows else 0
    head = "".join(f"<th>W{w}</th>" for w in range(weeks))
    body = "".join(
        f'<tr><td>{escape(c["cohort"])}</td><td>{c["size"]}</td>' + "".join(f'<td style="{_heat(v)}">{_pct(v)}</td>' for v in c["retention"]) + "</tr>"
        for c in cohort_rows)
    days = list(dau.items())
    mx = max([v for _, v in days] or [1])
    W, H, n = 900, 170, max(1, len(days) - 1)
    pts = [(i / n * W, H - 12 - v / mx * (H - 30)) for i, (d, v) in enumerate(days)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"0,{H} {line} {W},{H}" if pts else ""
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="var(--p)"><title>{escape(d)}: {v}</title></circle>' for (x, y), (d, v) in zip(pts, days)) if len(days) <= 45 else ""
    svg = (f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="none" role="img" aria-label="Daily active users"><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--p)" stop-opacity=".45"/><stop offset="1" stop-color="var(--p)" stop-opacity="0"/></linearGradient>'
           f'<linearGradient id="l" x1="0" x2="1"><stop offset="0" stop-color="var(--p)"/><stop offset="1" stop-color="var(--m)"/></linearGradient></defs><polygon points="{area}" fill="url(#g)"/><polyline points="{line}" fill="none" stroke="url(#l)" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>{dots}</svg>')
    ev = "".join(f"<tr><td>{escape(k)}</td><td>{v}</td></tr>" for k, v in summary["by_event"].items())
    t = f'<p class="note">Time to convert: {ttc["converted"]} users, median {ttc.get("median_hours", "-")} h, p90 {ttc.get("p90_hours", "-")} h.</p>' if ttc else ""
    first = escape(str(summary["first"])[:10]); last = escape(str(summary["last"])[:10])
    js = "const r=document.documentElement;document.getElementById('t').onclick=()=>{r.dataset.theme=(r.dataset.theme||(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light'))==='dark'?'light':'dark'}"
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title>'
            f'<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700&display=swap" rel="stylesheet"><style>{CSS}</style></head><body><div class="wrap">'
            f'<header><div class="brand"><i>F</i><div><h1>{escape(title)}</h1><div class="sub">{first} to {last}</div></div></div><button id="t" type="button">Light / dark</button></header>'
            f'<div class="cards"><div class="c"><span>Events</span><b>{summary["events"]:,}</b></div><div class="c"><span>Users</span><b>{summary["users"]:,}</b></div>'
            f'<div class="c"><span>Funnel conversion</span><b>{_pct(funnel_rows[-1]["of_first"])}</b></div><div class="c"><span>Event types</span><b>{len(summary["by_event"])}</b></div></div>'
            f'<h2>Funnel</h2><div class="panel"><div class="funnel">{steps}</div>{t}</div>'
            f'<h2>Weekly retention</h2><div class="panel"><table><tr><th>Cohort</th><th>Users</th>{head}</tr>{body}</table></div>'
            f'<h2>Daily active users</h2><div class="panel">{svg}</div><h2>Events</h2><div class="panel"><table class="evt">{ev}</table></div>'
            f'</div><script>{js}</script></body></html>')
