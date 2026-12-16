"""Draw the profile cards as SVG into assets/.

    python scripts/build.py            # static cards + streak card (needs GITHUB_TOKEN)
    python scripts/build.py --sample   # same, with made-up streak data for previewing
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "anandaayush09")
ASSETS = Path(__file__).resolve().parent.parent / "assets"

BG, BG2, LINE = "#0a1930", "#102a4c", "#1f4478"
BLUE, SKY, ICE, TEXT, MUTED = "#3b82f6", "#7dd3fc", "#dbeafe", "#f8fafc", "#9fb6d9"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"


def svg(w, h, title, body, css=""):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{title}">
<title>{title}</title>
<style>text{{font-family:{FONT}}}{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG}"/><stop offset="1" stop-color="{BG2}"/></linearGradient></defs>
<rect width="{w}" height="{h}" rx="14" fill="url(#g)"/>
{body}
</svg>
"""


def t(x, y, s, size=14, fill=TEXT, weight=400, anchor="start", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}" {extra}>{s}</text>'


def header():
    # A price curve with its forecast: the thing most of the projects do.
    actual = "M500 128 L530 112 L558 120 L586 84 L614 98 L642 62 L670 90 L698 74"
    forecast = "M698 74 L728 92 L756 58 L784 70 L816 40"
    body = "".join(f'<line x1="500" x2="816" y1="{y}" y2="{y}" stroke="{LINE}" stroke-width="1"/>' for y in (48, 88, 128))
    body += f'<path d="{actual}" fill="none" stroke="{BLUE}" stroke-width="3" stroke-linejoin="round"/>'
    body += f'<path d="{forecast}" fill="none" stroke="{SKY}" stroke-width="3" stroke-dasharray="7 6" class="f"/>'
    body += f'<circle cx="698" cy="74" r="5" fill="{ICE}"/>'
    body += t(40, 72, "Aayush M Anand", 36, TEXT, 700)
    body += t(40, 108, "AI systems and forecasting for energy markets", 18, SKY, 600)
    body += t(40, 136, "IIT Bombay · B.Tech + M.Tech, Energy Engineering", 14, MUTED)
    return svg(850, 170, "Aayush M Anand: AI systems and forecasting for energy markets", body,
               ".f{animation:d 1.6s linear infinite}@keyframes d{to{stroke-dashoffset:-26}}")


IMPACT = [
    ("13–15%", "lower mean wait", "multi-agent signal control", "(SUMO simulation)"),
    ("14.7%", "lower error", "than yesterday's price,", "IEX real-time forecasts"),
    ("16–23%", "better than naive", "5-day crude volatility", "(QLIKE, Brent and WTI)"),
    ("260k+", "forecasts", "walk-forward backtests", "across 13 models"),
]


def impact():
    body = t(32, 38, "Impact", 18, TEXT, 700)
    for i, (big, a, b, c) in enumerate(IMPACT):
        x = 32 + i * 200
        body += f'<rect x="{x}" y="54" width="186" height="120" rx="10" fill="{BG}" stroke="{LINE}"/>'
        body += t(x + 16, 92, big, 30, SKY, 700)
        body += t(x + 16, 114, a, 13, TEXT, 600)
        body += t(x + 16, 138, b, 12, MUTED) + t(x + 16, 156, c, 12, MUTED)
    alt = "Impact: " + "; ".join(" ".join(row) for row in IMPACT)
    return svg(850, 192, alt, body)


JOURNEY = [
    ("Nov 2021", "IIT Bombay", "Energy Engineering,", "dual degree"),
    ("Dec 2023", "CPRG", "Policy research:", "EVs, green hydrogen"),
    ("Apr 2024", "Dept. Gen. Sec.", "Represented the", "energy department"),
    ("May 2024", "Waaree Energies", "Electrolyser", "techno-economics"),
    ("May 2025", "Master's thesis", "Crude oil volatility", "and risk forecasting"),
    ("Jun 2025", "Realty AI, Edvanta", "Generative AI", "internships"),
    ("Jul 2026", "KAS Global", "Associate AI", "Researcher"),
]


def timeline():
    body = t(32, 38, "Journey", 18, TEXT, 700)
    xs = [78 + i * 116 for i in range(len(JOURNEY))]
    body += f'<line x1="{xs[0]}" x2="{xs[-1]}" y1="150" y2="150" stroke="{BLUE}" stroke-width="3" class="l"/>'
    for i, (x, (when, what, a, b)) in enumerate(zip(xs, JOURNEY)):
        up = i % 2 == 0
        top = 62 if up else 176
        card = f'<line x1="{x}" x2="{x}" y1="{142 if up else 158}" y2="{128 if up else 172}" stroke="{LINE}" stroke-width="2"/>'
        card += f'<rect x="{x - 66}" y="{top}" width="132" height="66" rx="9" fill="{BG}" stroke="{LINE}"/>'
        card += t(x, top + 20, what, 12, TEXT, 700, "middle")
        card += t(x, top + 39, a, 11, MUTED, 400, "middle") + t(x, top + 54, b, 11, MUTED, 400, "middle")
        card += f'<circle cx="{x}" cy="150" r="7" fill="{SKY}" stroke="{BG}" stroke-width="3"/>'
        card += t(x, 172 if up else 138, when, 11, SKY, 600, "middle")
        body += f'<g class="c" style="animation-delay:{i * .25}s">{card}</g>'
    alt = "Journey: " + "; ".join(f"{w} {n}, {a} {b}" for w, n, a, b in JOURNEY)
    css = (".c{animation:in .6s ease-out both}@keyframes in{from{opacity:0}to{opacity:1}}"
           ".l{stroke-dasharray:700;animation:dr 2s ease-out both}@keyframes dr{from{stroke-dashoffset:700}to{stroke-dashoffset:0}}")
    return svg(852, 262, alt, body, css)


def owl(x, y):
    return f"""<g transform="translate({x} {y})"><g class="bob">
<path d="M22 34 L30 4 L52 24 Z M118 34 L110 4 L88 24 Z" fill="{BLUE}"/>
<ellipse cx="70" cy="82" rx="56" ry="64" fill="{BLUE}"/>
<ellipse cx="70" cy="104" rx="34" ry="38" fill="{ICE}"/>
<path d="M52 96 q6 7 12 0 M76 96 q6 7 12 0 M64 112 q6 7 12 0" fill="none" stroke="{SKY}" stroke-width="3" stroke-linecap="round"/>
<path d="M16 70 q-10 34 16 56 q6 -30 -2 -54 Z M124 70 q10 34 -16 56 q-6 -30 2 -54 Z" fill="#2563eb"/>
<g class="eyes"><circle cx="49" cy="55" r="23" fill="{TEXT}"/><circle cx="91" cy="55" r="23" fill="{TEXT}"/>
<circle cx="52" cy="57" r="11" fill="{BG}"/><circle cx="88" cy="57" r="11" fill="{BG}"/>
<circle cx="56" cy="53" r="3.5" fill="{TEXT}"/><circle cx="92" cy="53" r="3.5" fill="{TEXT}"/></g>
<path d="M62 70 L78 70 L70 86 Z" fill="#fbbf24"/>
<path d="M46 144 v9 m7 -8 v9 m34 -9 v9 m7 -10 v9" stroke="#fbbf24" stroke-width="4" stroke-linecap="round"/>
</g></g>"""


def streaks(days, today):
    """days: {date: count}. Returns (current, longest). An empty today does not break the streak."""
    longest = run = 0
    for d in sorted(days):
        run = run + 1 if days[d] else 0
        longest = max(longest, run)
    d = today if days.get(today) else today - dt.timedelta(1)
    current = 0
    while days.get(d):
        current, d = current + 1, d - dt.timedelta(1)
    return current, longest


def graphql(query, **variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": variables}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    if "errors" in out:
        raise RuntimeError(out["errors"])
    return out["data"]["user"]["contributionsCollection"]


def fetch_days(today):
    years = graphql("query($u:String!){user(login:$u){contributionsCollection{contributionYears}}}", u=USER)
    days = {}
    q = ("query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){contributionsCollection(from:$f,to:$t)"
         "{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}")
    for y in years["contributionYears"]:
        cal = graphql(q, u=USER, f=f"{y}-01-01T00:00:00Z", t=f"{y}-12-31T23:59:59Z")["contributionCalendar"]
        for week in cal["weeks"]:
            for d in week["contributionDays"]:
                date = dt.date.fromisoformat(d["date"])
                if date <= today:
                    days[date] = d["contributionCount"]
    return days


def streak_card(days, today):
    current, longest = streaks(days, today)
    last = [today - dt.timedelta(i) for i in range(29, -1, -1)]
    total = sum(n for d, n in days.items() if (today - d).days < 365)
    body = owl(34, 24)
    body += t(210, 44, "Contribution streak", 18, TEXT, 700)
    for x, num, label in ((210, current, "day streak, now"), (390, longest, "days, longest streak"), (570, total, "contributions, past year")):
        body += t(x, 100, f"{num:,}", 40, SKY, 700) + t(x, 122, label, 13, MUTED)
    for i, d in enumerate(last):
        n = days.get(d, 0)
        fill = SKY if n >= 5 else BLUE if n else LINE
        body += f'<rect x="{210 + i * 20}" y="140" width="15" height="15" rx="4" fill="{fill}"/>'
    body += t(210, 176, "last 30 days", 11, MUTED)
    body += t(805, 176, f"updated {today:%d %b %Y}", 11, MUTED, 400, "end")
    css = (".bob{animation:b 3s ease-in-out infinite}@keyframes b{50%{transform:translateY(-4px)}}"
           ".eyes{transform-origin:70px 55px;animation:k 5s infinite}@keyframes k{0%,94%,100%{transform:scaleY(1)}97%{transform:scaleY(.1)}}")
    alt = f"Contribution streak: current streak {current}, longest streak {longest} days, {total} contributions in the last year"
    return svg(850, 192, alt, body, css)


def main():
    today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5, minutes=30)).date()  # IST
    if "--sample" in sys.argv:
        days = {today - dt.timedelta(i): (i * 7) % 9 if i % 11 != 10 else 0 for i in range(120)}
    else:
        days = fetch_days(today)
    ASSETS.mkdir(exist_ok=True)
    for name, content in (("header", header()), ("impact", impact()), ("timeline", timeline()),
                          ("streak", streak_card(days, today))):
        (ASSETS / f"{name}.svg").write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    d = dt.date(2026, 1, 10)
    ago = lambda i: d - dt.timedelta(i)
    assert streaks({ago(0): 0, ago(1): 2, ago(2): 1, ago(3): 0, ago(4): 1}, d) == (2, 2)
    assert streaks({ago(0): 1, ago(1): 0}, d) == (1, 1)
    assert streaks({}, d) == (0, 0)
    main()
