"""Draw the profile cards as SVG into assets/:  python scripts/build.py"""
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"

BG, BG2, LINE = "#fff8ef", "#ffeadb", "#ecc6ae"
CORAL, PISTACHIO, APRICOT, TEXT, MUTED = "#c4432b", "#52701c", "#a45c00", "#3b251d", "#6e564a"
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
    body += f'<path d="{actual}" fill="none" stroke="{CORAL}" stroke-width="3" stroke-linejoin="round"/>'
    body += f'<path d="{forecast}" fill="none" stroke="{PISTACHIO}" stroke-width="3" stroke-dasharray="7 6" class="f"/>'
    body += f'<circle cx="698" cy="74" r="6" fill="{APRICOT}"/>'
    body += t(40, 72, "Aayush M Anand", 36, TEXT, 700)
    body += t(40, 108, "AI systems and forecasting for energy markets", 18, PISTACHIO, 600)
    body += t(40, 136, "IIT Bombay · B.Tech + M.Tech, Energy Engineering", 14, MUTED)
    return svg(850, 170, "Aayush M Anand: AI systems and forecasting for energy markets", body,
               ".f{animation:d 1.6s linear infinite}@keyframes d{to{stroke-dashoffset:-26}}")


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
    body += f'<line x1="{xs[0]}" x2="{xs[-1]}" y1="150" y2="150" stroke="{LINE}" stroke-width="3" class="l"/>'
    for i, (x, (when, what, a, b)) in enumerate(zip(xs, JOURNEY)):
        up = i % 2 == 0
        accent = (CORAL, PISTACHIO, APRICOT)[i % 3]
        top = 62 if up else 176
        card = f'<line x1="{x}" x2="{x}" y1="{142 if up else 158}" y2="{128 if up else 172}" stroke="{LINE}" stroke-width="2"/>'
        card += f'<rect x="{x - 66}" y="{top}" width="132" height="66" rx="9" fill="#ffffff" stroke="{LINE}"/>'
        card += t(x, top + 20, what, 12, TEXT, 700, "middle")
        card += t(x, top + 39, a, 11, MUTED, 400, "middle") + t(x, top + 54, b, 11, MUTED, 400, "middle")
        card += f'<circle cx="{x}" cy="150" r="7" fill="{accent}" stroke="{BG}" stroke-width="3"/>'
        card += t(x, 172 if up else 138, when, 11, accent, 600, "middle")
        body += f'<g class="c" style="animation-delay:{i * .25}s">{card}</g>'
    alt = "Journey: " + "; ".join(f"{w} {n}, {a} {b}" for w, n, a, b in JOURNEY)
    css = (".c{animation:in .6s ease-out both}@keyframes in{from{opacity:0}to{opacity:1}}"
           ".l{stroke-dasharray:700;animation:dr 2s ease-out both}@keyframes dr{from{stroke-dashoffset:700}to{stroke-dashoffset:0}}")
    return svg(852, 262, alt, body, css)


def main():
    ASSETS.mkdir(exist_ok=True)
    for name, content in (("banner-light", header()), ("journey-light", timeline())):
        (ASSETS / f"{name}.svg").write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
