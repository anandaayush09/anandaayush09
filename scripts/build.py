"""Draw the profile cards as SVG into assets/:  python scripts/build.py"""
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"

# Warm paper, dark ink, soft pastels. Edit the text below, then run this file.
INK, SOFT, PAPER = "#33241f", "#6a5750", "#fffaf2"
PEACH, PISTACHIO, LILAC, BUTTER, CORAL = "#ffd9c7", "#dcedb9", "#e9dcfa", "#ffe9a8", "#ff8a70"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"


def svg(w, h, alt, body, css=""):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{alt}">
<title>{alt}</title>
<style>text{{font-family:{FONT}}}{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
{body}
</svg>
"""


def t(x, y, s, size=15, fill=INK, weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{s}</text>'


def box(x, y, w, h, fill, r=16, shadow=6):
    """A sticker: outlined block with a solid offset shadow."""
    return (f'<rect x="{x + shadow}" y="{y + shadow}" width="{w}" height="{h}" rx="{r}" fill="{INK}"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{INK}" stroke-width="2.5"/>')


def hero():
    b = box(3, 3, 838, 244, PAPER)
    b += t(36, 58, "Hi, I'm", 20, SOFT, 600)
    b += t(34, 108, "Aayush Anand", 48, INK, 800)
    b += t(36, 146, "Agentic AI Developer · Energy Systems Engineer", 21, "#b43a22", 700)
    b += t(36, 176, "I build LLM agents that check their own work.", 18, INK)
    b += f'<rect x="36" y="196" width="318" height="32" rx="16" fill="{PISTACHIO}" stroke="{INK}" stroke-width="2"/>'
    b += f'<circle cx="56" cy="212" r="6" fill="#4d7c0f" class="p"/>' + t(72, 218, "Open to AI engineering roles", 16, INK, 700)
    # generate -> judge -> ship, with a retry loop back
    for y, label, fill in ((34, "generate", PEACH), (102, "judge", LILAC), (170, "ship", BUTTER)):
        b += box(618, y, 164, 44, fill, 12, 4) + t(700, y + 29, label, 19, INK, 700, "middle")
    b += f'<path d="M700 82 v16 M700 150 v16" stroke="{INK}" stroke-width="2.5"/>'
    b += f'<path d="M618 124 C560 124 560 56 612 56" fill="none" stroke="{CORAL}" stroke-width="3" stroke-dasharray="7 6" class="f"/>'
    b += f'<path d="M604 49 L616 56 L604 63" fill="none" stroke="{CORAL}" stroke-width="3"/>'
    b += t(566, 94, "retry", 15, "#b43a22", 700, "middle")
    css = (".f{animation:d 1.4s linear infinite}@keyframes d{to{stroke-dashoffset:-26}}"
           ".p{animation:o 1.8s ease-in-out infinite}@keyframes o{50%{opacity:.25}}")
    return svg(850, 256, "Aayush Anand, Agentic AI Developer and Energy Systems Engineer. I build LLM agents that check their own work. Open to AI engineering roles.", b, css)


def work():
    b = box(3, 3, 838, 196, LILAC)
    b += t(32, 44, "Work", 22, INK, 800)
    b += t(816, 44, "MySellerCentral · KAS Global Commerce · Jul – Nov 2026", 15, SOFT, 600, "end")
    for x, title, lines in (
        (30, "A+ content platform", ("Multi-agent generation for Amazon sellers.", "An LLM judge runs 18 image checks and", "retries before anything is delivered.")),
        (432, "Listing quality engine", ("Scores listing text and images on a", "100-point rubric of 33 weighted checks,", "then rewrites with numbers grounded.")),
    ):
        b += box(x, 66, 380, 110, PAPER, 12, 4) + t(x + 18, 94, title, 18, INK, 700)
        for i, line in enumerate(lines):
            b += t(x + 18, 120 + i * 21, line, 15, SOFT)
    return svg(850, 208, "Work at MySellerCentral and KAS Global Commerce, July to November 2026: a multi-agent A+ content platform with an 18-check LLM judge, and a listing quality engine with 33 weighted checks.", b)


PROJECTS = {
    "traffic": (PEACH, "Agentic traffic", ("Reinforcement learning agents run the", "signals; an LLM layer handles incidents."),
                "13–15% lower wait in simulation", "RL · LangGraph · SUMO"),
    "grounded": (PISTACHIO, "Grounded or not", ("Checks an AI answer claim by claim", "against the policy it should follow."),
                 "Shows the line that backs each claim", "Python · LLM evaluation"),
    "rtm": (BUTTER, "RTM price forecast", ("Real-time electricity prices on the", "Indian Energy Exchange, with an app."),
            "14.7% lower error than yesterday", "LightGBM · Streamlit · DVC"),
    "oil": (LILAC, "Crude oil risk", ("Volatility and tail-risk forecasts for", "Brent and WTI. My Master's thesis."),
            "16–23% better than naive at 5 days", "HAR · GARCH · backtesting"),
}


def card(fill, name, lines, proof, stack):
    b = box(3, 3, 404, 212, fill)
    b += t(26, 46, name, 24, INK, 800) + t(382, 46, "↗", 22, INK, 700, "end")
    for i, line in enumerate(lines):
        b += t(26, 78 + i * 23, line, 17, INK)
    b += f'<rect x="24" y="128" width="362" height="34" rx="17" fill="{PAPER}" stroke="{INK}" stroke-width="2"/>'
    b += t(205, 150, proof, 16, INK, 700, "middle")
    b += t(26, 194, stack, 15, SOFT, 600)
    return svg(415, 224, f"{name}: {' '.join(lines)} {proof}. {stack}.", b)


JOURNEY = [("2021", "IIT Bombay", "Energy Engg."), ("2023", "CPRG", "Policy research"), ("2024", "Waaree", "Research analyst"),
           ("2024", "Gen. Secretary", "Energy dept."), ("2025", "Edvanta", "AI developer"), ("2026", "MySellerCentral", "Agentic AI")]


def journey():
    b = box(3, 3, 838, 156, PAPER)
    b += t(32, 40, "Path so far", 22, INK, 800)
    b += f'<line x1="86" x2="766" y1="78" y2="78" stroke="{INK}" stroke-width="3"/>'
    for i, (year, what, role) in enumerate(JOURNEY):
        x = 86 + i * 136
        fill = (PEACH, PISTACHIO, BUTTER, LILAC)[i % 4]
        b += f'<circle cx="{x}" cy="78" r="10" fill="{fill}" stroke="{INK}" stroke-width="2.5"/>'
        b += t(x, 110, what, 16, INK, 700, "middle") + t(x, 130, role, 14, SOFT, 400, "middle") + t(x, 148, year, 13, SOFT, 700, "middle")
    return svg(850, 168, "Path so far: " + "; ".join(" ".join(j) for j in JOURNEY), b)


def main():
    ASSETS.mkdir(exist_ok=True)
    cards = {"hero": hero(), "work": work(), "path": journey()}
    cards.update({f"project-{k}": card(*v) for k, v in PROJECTS.items()})
    for name, content in cards.items():
        (ASSETS / f"{name}.svg").write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
