"""Draw the profile cards as SVG into assets/:  python scripts/build.py

Theme: Hum (cut paper and card stock), with its blue ink and blue accent swapped for warm ones.
Text is drawn as outlines from Quicksand (SIL Open Font License), which must be installed,
so the cards look the same for every visitor. Edit the words below, then run this file.
"""
import math
import os
import random
import struct
from functools import lru_cache
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"


# ---- tokens (OKLCH) ----------------------------------------------------------
def oklch(l, c, h):
    a, b = c * math.cos(math.radians(h)), c * math.sin(math.radians(h))
    x, y, z = ((l + .3963377774 * a + .2158037573 * b) ** 3,
               (l - .1055613458 * a - .0638541728 * b) ** 3,
               (l - .0894841775 * a - 1.2914855480 * b) ** 3)
    rgb = (4.0767416621 * x - 3.3077115913 * y + .2309699292 * z,
           -1.2684380046 * x + 2.6097574011 * y - .3413193965 * z,
           -.0041960863 * x - .7034186147 * y + 1.7076147010 * z)
    srgb = (12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055 for v in (max(0, min(1, v)) for v in rgb))
    return "#" + "".join(f"{round(v * 255):02x}" for v in srgb)


PAPER, PAPER_2, FRINGE = oklch(.97, .012, 95), oklch(.945, .022, 85), oklch(.992, .006, 95)
INK, INK_2, RULE = oklch(.24, .03, 40), oklch(.43, .03, 40), oklch(.87, .016, 95)
PEAR, PEAR_DEEP = oklch(.87, .175, 96), oklch(.72, .16, 92)
CORAL, CORAL_SOFT, CORAL_INK = oklch(.72, .17, 28), oklch(.86, .075, 35), oklch(.52, .17, 30)
MINT, MINT_DEEP = oklch(.85, .12, 152), oklch(.48, .12, 155)
SAND, EDGE, KRAFT = oklch(.86, .07, 76), oklch(.74, .06, 75), oklch(.63, .085, 62)


# ---- Quicksand outlines ------------------------------------------------------
class Font:
    def __init__(self, filename):
        dirs = [Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Windows/Fonts", Path("C:/Windows/Fonts"),
                Path.home() / "Library/Fonts", Path.home() / ".fonts", Path("/usr/share/fonts/truetype/quicksand")]
        path = next((d / filename for d in dirs if (d / filename).exists()), None)
        if not path:
            raise SystemExit(f"Install the Quicksand font first ({filename} not found).")
        self.d = d = path.read_bytes()
        n = struct.unpack_from(">H", d, 4)[0]
        self.t = {d[12 + i * 16:16 + i * 16].decode(): struct.unpack_from(">I", d, 20 + i * 16)[0] for i in range(n)}
        self.upm = struct.unpack_from(">H", d, self.t["head"] + 18)[0]
        self.long_loca = struct.unpack_from(">h", d, self.t["head"] + 50)[0]
        self.metrics = struct.unpack_from(">H", d, self.t["hhea"] + 34)[0]
        self.cmap = self._cmap()

    def _cmap(self):
        d, base = self.d, self.t["cmap"]
        for i in range(struct.unpack_from(">H", d, base + 2)[0]):
            pid, eid, off = struct.unpack_from(">HHI", d, base + 4 + i * 8)
            s = base + off
            if (pid, eid) == (3, 1) and struct.unpack_from(">H", d, s)[0] == 4:
                n = struct.unpack_from(">H", d, s + 6)[0] // 2
                arr = lambda o: struct.unpack_from(f">{n}H", d, s + o)
                ends, starts, deltas, ranges = arr(14), arr(16 + 2 * n), arr(16 + 4 * n), arr(16 + 6 * n)
                out = {}
                for k in range(n):
                    for c in range(starts[k], min(ends[k], 0xFFFE) + 1):
                        if ranges[k]:
                            g = struct.unpack_from(">H", d, s + 16 + 6 * n + 2 * k + ranges[k] + 2 * (c - starts[k]))[0]
                            g = (g + deltas[k]) & 0xFFFF if g else 0
                        else:
                            g = (c + deltas[k]) & 0xFFFF
                        out[chr(c)] = g
                return out
        raise SystemExit("Unsupported font file.")

    def advance(self, g):
        return struct.unpack_from(">H", self.d, self.t["hmtx"] + 4 * min(g, self.metrics - 1))[0]

    @lru_cache(maxsize=None)
    def contours(self, g):
        d, loca = self.d, self.t["loca"]
        a, b = (struct.unpack_from(">II", d, loca + 4 * g) if self.long_loca
                else (2 * v for v in struct.unpack_from(">HH", d, loca + 2 * g)))
        if a == b:
            return ()
        p = self.t["glyf"] + a
        n = struct.unpack_from(">h", d, p)[0]
        p += 10
        if n < 0:  # composite glyph
            out = []
            while True:
                flags, part = struct.unpack_from(">HH", d, p)
                p += 4
                fmt = ">hh" if flags & 1 else ">bb"
                dx, dy = struct.unpack_from(fmt, d, p)
                p += struct.calcsize(fmt)
                p += 2 if flags & 8 else 4 if flags & 64 else 8 if flags & 128 else 0
                out += [tuple((x + dx, y + dy, on) for x, y, on in c) for c in self.contours(part)]
                if not flags & 32:
                    return tuple(out)
        ends = struct.unpack_from(f">{n}H", d, p)
        p += 2 * n
        p += 2 + struct.unpack_from(">H", d, p)[0]
        flags = []
        while len(flags) <= ends[-1]:
            f = d[p]
            p += 1
            flags.append(f)
            if f & 8:
                flags += [f] * d[p]
                p += 1

        def coords(p, short, same):
            v, out = 0, []
            for f in flags:
                if f & short:
                    v += d[p] if f & same else -d[p]
                    p += 1
                elif not f & same:
                    v += struct.unpack_from(">h", d, p)[0]
                    p += 2
                out.append(v)
            return out, p

        xs, p = coords(p, 2, 16)
        ys, p = coords(p, 4, 32)
        pts = [(x, y, f & 1) for x, y, f in zip(xs, ys, flags)]
        return tuple(tuple(pts[s:e + 1]) for s, e in zip((0,) + tuple(e + 1 for e in ends), ends))

    def width(self, s, size):
        return sum(self.advance(self.cmap.get(c, 0)) for c in s) * size / self.upm

    def path(self, s, x, y, size):
        k, out = size / self.upm, []
        for ch in s:
            g = self.cmap.get(ch, 0)
            for c in self.contours(g):
                pts = [(x + px * k, y - py * k, on) for px, py, on in c]
                mid = lambda p, q: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 1)
                i = next((i for i, p in enumerate(pts) if p[2]), None)
                pts = pts[i:] + pts[:i] if i is not None else [mid(pts[-1], pts[0])] + pts
                out.append(f"M{pts[0][0]:.1f} {pts[0][1]:.1f}")
                ctrl = None
                for p in pts[1:] + pts[:1]:
                    if p[2]:
                        out.append(f"Q{ctrl[0]:.1f} {ctrl[1]:.1f} {p[0]:.1f} {p[1]:.1f}" if ctrl else f"L{p[0]:.1f} {p[1]:.1f}")
                        ctrl = None
                    else:
                        if ctrl:
                            m = mid(ctrl, p)
                            out.append(f"Q{ctrl[0]:.1f} {ctrl[1]:.1f} {m[0]:.1f} {m[1]:.1f}")
                        ctrl = p
                out.append("Z")
            x += self.advance(g) * k
        return "".join(out)


BOLD, MEDIUM = Font("Quicksand-Bold.ttf"), Font("Quicksand-Medium.ttf")


def t(x, y, s, size, fill=INK, font=BOLD, anchor="start"):
    if anchor == "middle":
        x -= font.width(s, size) / 2
    return f'<path fill="{fill}" d="{font.path(s, x, y, size)}"/>'


# ---- cut paper ---------------------------------------------------------------
def torn(x, y, w, h, seed, rough=3.2, step=11):
    """A rectangle with hand-torn edges, the same tear on every run."""
    r = random.Random(seed)
    pts = []
    for x0, y0, x1, y1, nx, ny in ((x, y, x + w, y, 0, 1), (x + w, y, x + w, y + h, -1, 0),
                                   (x + w, y + h, x, y + h, 0, -1), (x, y + h, x, y, 1, 0)):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(n):
            j = r.uniform(-rough, rough)
            pts.append(f"{x0 + (x1 - x0) * i / n + nx * j:.1f},{y0 + (y1 - y0) * i / n + ny * j:.1f}")
    return " ".join(pts)


def sheet(x, y, w, h, fill, seed):
    """Fibre fringe, then the paper, then its grain."""
    top = torn(x, y, w, h, seed)
    return (f'<polygon points="{torn(x - 1, y - 1, w + 3, h + 3, seed + 1, 4)}" fill="{FRINGE}" filter="url(#lift)"/>'
            f'<polygon points="{top}" fill="{fill}"/><polygon points="{top}" filter="url(#grain)" opacity=".5"/>')


def stock(x, y, w, h, fill, edge, r=16):
    """A pressable card-stock control: flat face, solid edge below."""
    return (f'<rect x="{x}" y="{y + 5}" width="{w}" height="{h}" rx="{r}" fill="{edge}"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>')


def svg(w, h, alt, body, css=""):
    alt = alt.replace("&", "and").replace('"', "'")
    style = f"<style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>" if css else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{alt}">
<title>{alt}</title>{style}
<defs>
<filter id="lift" x="-10%" y="-20%" width="120%" height="150%"><feDropShadow dx="3" dy="6" stdDeviation="5" flood-color="{INK}" flood-opacity=".28"/></filter>
<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 .45  0 0 0 0 .32  0 0 0 0 .2  0 0 0 .28 0"/><feComposite operator="in" in2="SourceGraphic"/></filter>
</defs>
{body}
</svg>
"""


# ---- the page ----------------------------------------------------------------
def hero():
    b = sheet(22, 24, 812, 332, CORAL_SOFT, 7) + sheet(10, 10, 812, 332, PAPER, 3)
    b += t(44, 100, "Aayush Anand", 70)
    b += t(46, 146, "Agentic AI Developer and Energy Systems Engineer", 27, CORAL_INK)
    b += t(46, 186, "I build LLM agents that check their own work.", 21, INK_2, MEDIUM)
    b += f'<polygon points="{torn(34, 214, 764, 102, 11)}" fill="{KRAFT}"/>'
    for i, (word, fill, edge) in enumerate((("generate", PEAR, PEAR_DEEP), ("check", CORAL, CORAL_INK),
                                            ("retry", SAND, EDGE), ("ship", MINT, MINT_DEEP))):
        x = 62 + i * 184
        b += f'<g class="k" style="animation-delay:{.4 + i * .45}s">{stock(x, 234, 156, 56, fill, edge)}{t(x + 78, 272, word, 28, anchor="middle")}</g>'
    css = ".k{animation:press .45s cubic-bezier(.34,1.56,.64,1) 2 both}@keyframes press{50%{transform:translateY(5px)}}"
    return svg(850, 372, "Aayush Anand, Agentic AI Developer and Energy Systems Engineer. I build LLM agents that check their own work.", b, css)


def button(label, fill, edge, width):
    return svg(width, 66, label, stock(3, 3, width - 6, 54, fill, edge) + t(width / 2, 37, label, 20, anchor="middle"))


def work():
    b, alt = "", []
    for x, seed, fill, title, figure, lines in (
        (8, 21, PEAR, "A+ content platform", "18", ("image checks an LLM judge", "runs before delivery")),
        (432, 33, MINT, "Listing quality engine", "33", ("weighted checks on a", "100-point listing rubric")),
    ):
        b += sheet(x, 8, 404, 196, fill, seed)
        b += t(x + 28, 52, title, 25)
        b += t(x + 26, 138, figure, 76)
        for i, line in enumerate(lines):
            b += t(x + 140, 107 + i * 27, line, 19, INK, MEDIUM)
        b += t(x + 28, 178, "Multi-agent, for Amazon sellers" if figure == "18" else "Text and images, then rewrites", 17, INK_2, MEDIUM)
        alt.append(f"{title}: {figure} {' '.join(lines)}")
    return svg(850, 220, ". ".join(alt), b)


def card(seed, fill, title, lines, figure=None, unit=(), steps=()):
    b = sheet(8, 8, 392, 226, fill, seed)
    b += t(34, 56, title, 27)
    for i, line in enumerate(lines):
        b += t(34, 88 + i * 25, line, 18, INK, MEDIUM)
    if figure:
        b += t(34, 196, figure, 48)
        fx = 50 + BOLD.width(figure, 48)
        for i, line in enumerate(unit):
            b += t(fx, 176 + i * 21, line, 16, INK_2, MEDIUM)
    x = 30
    for step in steps:
        w = BOLD.width(step, 16) + 20
        b += stock(x, 164, w, 36, PAPER, EDGE, 10) + t(x + w / 2, 188, step, 16, anchor="middle")
        x += w + 8
    return svg(415, 248, f"{title}: {' '.join(lines)} {figure or ''} {' '.join(unit)} {', '.join(steps)}", b)


PROJECTS = {
    "video": (41, CORAL_SOFT, "Video narration", ("Finds a video's key moments and", "adds an AI avatar to introduce them."),
              None, (), ("transcribe", "pick", "narrate", "stitch")),
    "solar": (43, MINT, "Solar-LPG cooking", ("Solar cooking for a hostel mess,", "modelled hour by hour."),
              "454", ("LPG cylinders a year,", "14 dishes, no storage")),
    "rtm": (47, PEAR, "RTM price forecast", ("Real-time electricity prices on", "the Indian Energy Exchange."),
            "14.7%", ("lower error than", "yesterday's price")),
    "oil": (53, SAND, "Crude oil risk", ("Volatility and tail risk for Brent", "and WTI. My Master's thesis."),
            "16–23%", ("better than naive", "at 5 days")),
}

JOURNEY = [("IIT Bombay", "Energy, 2021", "o", CORAL), ("CPRG", "Policy, 2023", "u", PEAR_DEEP),
           ("Waaree", "Research, 2024", "*", MINT_DEEP), ("Gen. Secretary", "Department, 2024", "x", CORAL),
           ("Edvanta", "AI developer, 2025", "o", PEAR_DEEP), ("MySellerCentral", "Agentic AI, 2026", "*", CORAL)]


def journey():
    """A bed of plants set in type: each stop grows a little taller than the last."""
    b = sheet(10, 10, 822, 262, PAPER, 61)
    b += f'<polygon points="{torn(26, 190, 790, 20, 63, 3.5, 9)}" fill="{KRAFT}"/>'
    for i, (name, role, head, colour) in enumerate(JOURNEY):
        x, top = 92 + i * 132, 132 - i * 17
        b += f'<path d="M{x} 194 V{top + 8}" stroke="{MINT_DEEP}" stroke-width="7" stroke-linecap="round" fill="none"/>'
        for n, ly in enumerate(range(170, top + 22, -30)):
            side = -1 if n % 2 else 1
            b += f'<path d="M{x} {ly} q{side * 22} 0 {side * 24} -18" stroke="{MINT_DEEP}" stroke-width="6" stroke-linecap="round" fill="none"/>'
        glyph_y = {"*": top + 22, "o": top + 9, "u": top + 8, "x": top + 8}[head]
        b += t(x, glyph_y, head, 52, colour, anchor="middle")
        b += t(x, 234, name, 16, anchor="middle") + t(x, 256, role, 13.5, INK_2, MEDIUM, "middle")
    return svg(850, 286, "Path so far: " + "; ".join(f"{n}, {r}" for n, r, _, _ in JOURNEY), b)


def main():
    ASSETS.mkdir(exist_ok=True)
    cards = {"hero": hero(), "work": work(), "path": journey(),
             "button-linkedin": button("Message me about AI roles", PEAR, PEAR_DEEP, 312),
             "button-repos": button("See all repositories", PAPER_2, EDGE, 252)}
    cards.update({f"project-{k}": card(*v) for k, v in PROJECTS.items()})
    for old in ASSETS.glob("*.svg"):
        old.unlink()
    for name, content in cards.items():
        (ASSETS / f"{name}.svg").write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
