"""Draw the profile graphics as SVG into assets/:  python scripts/build.py

Hallmark, custom. Idea: the name is built from flat blocks, and the whole page is cut from the same blocks.
Text is drawn as outlines from Quicksand (SIL Open Font License), which must be installed.
Every colour is a token below. Edit the words, then run this file.
"""
import math
import os
import struct
from functools import lru_cache
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"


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


# ---- tokens (OKLCH) ----------------------------------------------------------
TOMATO, PINK, BUTTER = oklch(.68, .2, 34), oklch(.82, .11, 355), oklch(.89, .15, 92)
LIME, LEAF = oklch(.89, .17, 125), oklch(.49, .11, 152)
WINE, CREAM, BLUSH = oklch(.26, .08, 12), oklch(.965, .018, 90), oklch(.93, .035, 20)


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


def t(x, y, s, size, fill, font=BOLD, anchor="start"):
    if anchor == "middle":
        x -= font.width(s, size) / 2
    return f'<path fill="{fill}" d="{font.path(s, x, y, size)}"/>'


def svg(w, h, alt, body, css="", radius=20):
    alt = alt.replace("&", "and").replace('"', "'")
    style = f"<style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>" if css else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{alt}">
<title>{alt}</title>{style}
<clipPath id="c"><rect width="{w}" height="{h}" rx="{radius}"/></clipPath>
<g clip-path="url(#c)">{body}</g>
</svg>
"""


def rect(x, y, w, h, fill, r=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'


def shape(d, fill):
    return f'<path fill="{fill}" fill-rule="evenodd" d="{d}"/>'


# ---- letters built from blocks, on a 100 x 100 grid --------------------------
def ring(cx, cy, r):
    return f"M{cx - r} {cy}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0Z"


LETTERS = {
    "A": "M0 100V50A50 50 0 0 1 100 50V100H65V76H35V100Z" + ring(50, 45, 13),
    "Y": "M0 0H34L50 27L66 0H100L67 54V100H33V54Z",
    "U": "M0 0H32V52A18 18 0 0 0 68 52V0H100V50A50 50 0 0 1 0 50Z",
    "S": "M100 0H31A31 31 0 0 0 31 62H63A5 5 0 0 1 63 72H0V100H69A31 31 0 0 0 69 38H37A5 5 0 0 1 37 28H100Z",
    "H": "M0 0H33V34H67V0H100V100H67V66H33V100H0Z",
    "N": "M0 0H34L68 52V0H100V100H66L32 48V100H0Z",
    "D": "M0 0H50A50 50 0 0 1 50 100H0Z" + ring(43, 50, 15),
}
MOSAIC = (
    (("A", TOMATO, BUTTER), ("A", PINK, WINE), ("Y", LEAF, LIME), ("U", BUTTER, TOMATO), ("S", WINE, PINK), ("H", LIME, LEAF)),
    (("A", LEAF, PINK), ("N", BUTTER, WINE), ("A", PINK, TOMATO), ("N", WINE, LIME), ("D", TOMATO, CREAM), (None, CREAM, TOMATO)),
)
TILE = 141


# ---- the page ----------------------------------------------------------------
def hero():
    b = ""
    for row, tiles in enumerate(MOSAIC):
        for col, (letter, ground, ink) in enumerate(tiles):
            x, y = col * TILE, row * TILE
            b += rect(x, y, TILE, TILE, ground)
            if letter:
                art = f'<g transform="translate({x + 24} {y + 24}) scale(.93)">{shape(LETTERS[letter], ink)}</g>'
                cls = "in"
            else:  # the last tile: a flower that turns once
                art = "".join(f'<ellipse cx="{x + 70.5}" cy="{y + 43}" rx="15" ry="30" fill="{ink}" '
                              f'transform="rotate({a} {x + 70.5} {y + 70.5})"/>' for a in range(0, 360, 60))
                art += f'<circle cx="{x + 70.5}" cy="{y + 70.5}" r="17" fill="{BUTTER}"/>'
                cls = "spin"
            b += f'<g class="{cls}" style="animation-delay:{(row * 6 + col) * .07:.2f}s">{art}</g>'
    css = (".in,.spin{transform-box:fill-box;transform-origin:center}"
           ".in{animation:pop .55s cubic-bezier(.34,1.56,.64,1) both}"
           ".spin{animation:turn 2.4s cubic-bezier(.22,1,.36,1) both}"
           "@keyframes pop{from{transform:scale(0) rotate(-90deg)}}"
           "@keyframes turn{from{transform:rotate(-360deg) scale(.2)}}")
    return svg(TILE * 6, TILE * 2, "Aayush Anand", b, css)


def button(label, fill, ink, width):
    return svg(width, 52, label, rect(0, 0, width, 52, fill) + t(width / 2, 33, label, 19, ink, anchor="middle"), radius=26)


def work(stacked=False):
    w, h = (423, 420) if stacked else (846, 210)
    b, alt = "", []
    for i, (ground, figure, title, lines) in enumerate((
        (PINK, "18", "A+ content platform", ("image checks by an LLM judge", "before anything is delivered")),
        (LIME, "33", "Listing quality engine", ("weighted checks on a", "100-point listing rubric")),
    )):
        x, y = (0, i * 210) if stacked else (i * 423, 0)
        b += rect(x, y, 423, 210, ground)
        b += t(x + 28, y + 126, figure, 128, WINE)
        fx = x + 40 + BOLD.width(figure, 128)
        for j, line in enumerate(lines):
            b += t(fx, y + 86 + j * 26, line, 16, WINE, MEDIUM)
        b += t(x + 30, y + 178, title, 30, WINE)
        alt.append(f"{title}: {figure} {' '.join(lines)}")
    return svg(w, h, ". ".join(alt), b)


# one big shape per project, drawn in the card's top right
ART = {
    "video": '<path d="M300 40 L380 88 L300 136 Z" fill="{a}" stroke="{a}" stroke-width="22" stroke-linejoin="round"/>',
    "solar": '<path d="M262 112a62 62 0 0 1 124 0Z" fill="{a}"/>'
             '<rect x="262" y="124" width="124" height="12" rx="6" fill="{a}"/><rect x="286" y="146" width="76" height="12" rx="6" fill="{a}"/>',
    "rtm": "".join(f'<rect x="{262 + i * 33}" y="{y}" width="25" height="{140 - y}" rx="12.5" fill="{{a}}"/>'
                   for i, y in enumerate((36, 62, 50, 92))),
    "oil": '<path d="M330 30C330 30 378 84 378 112A48 48 0 0 1 282 112C282 84 330 30 330 30Z" fill="{a}"/>',
}
PROJECTS = {
    "video": (TOMATO, BUTTER, WINE, "Video narration", ("Finds a video’s key moments;", "an AI avatar introduces them."), None),
    "solar": (BUTTER, TOMATO, WINE, "Solar-LPG cooking", ("LPG cylinders a year for a hostel", "mess: 14 dishes, no storage."), "454"),
    "rtm": (LEAF, LIME, CREAM, "RTM price forecast", ("lower error than yesterday’s", "price, on Indian power."), "14.7%"),
    "oil": (PINK, WINE, WINE, "Crude oil risk", ("better than naive at 5 days,", "for Brent and WTI."), "16–23%"),
}


def card(key, ground, accent, ink, title, lines, figure, small=False):
    b = rect(0, 0, 415, 270, ground) + ART[key].format(a=accent)
    if figure:
        b += t(28, 110, figure, 68 if small else 60, ink)
    b += t(28, 232 if small else 190, title, min(44, 360 * 100 / BOLD.width(title, 100)) if small else 31, ink)
    for i, line in enumerate(() if small else lines):
        b += t(29, 222 + i * 27, line, 20, ink, MEDIUM)
    return svg(415, 270, f"{title}: {figure or ''} {' '.join(lines)}", b)


JOURNEY = [("IIT Bombay", "Energy, 2021"), ("CPRG", "Policy, 2023"), ("Waaree", "Research, 2024"),
           ("Gen. Secretary", "Department, 2024"), ("Edvanta", "AI developer, 2025"), ("MySellerCentral", "Agentic AI, 2026")]


def journey(cols=6):
    """Six discs, each a sixth fuller than the last."""
    w, h = cols * 141, 6 // cols * 184
    b = rect(0, 0, w, h, BLUSH)
    for i, (name, role) in enumerate(JOURNEY):
        x, y, r = 70.5 + i % cols * 141, 62 + i // cols * 184, 34
        b += f'<circle cx="{x}" cy="{y}" r="{r}" fill="{CREAM}"/>'
        if i == 5:
            b += f'<circle cx="{x}" cy="{y}" r="{r}" fill="{TOMATO}"/>'
        else:
            a = math.radians((i + 1) * 60)
            b += shape(f"M{x} {y}V{y - r}A{r} {r} 0 {int(i > 2)} 1 {x + r * math.sin(a):.1f} {y - r * math.cos(a):.1f}Z", TOMATO)
        b += t(x, y + 72, name, 15.5, WINE, anchor="middle") + t(x, y + 96, role, 13.5, WINE, MEDIUM, "middle")
    return svg(w, h, "Path so far: " + "; ".join(f"{n}, {r}" for n, r in JOURNEY), b)


def main():
    ASSETS.mkdir(exist_ok=True)
    cards = {"name": hero(), "shipped": work(), "shipped-phone": work(True), "steps": journey(), "steps-phone": journey(3),
             "link-linkedin": button("Message me about AI roles", TOMATO, WINE, 290),
             "link-repos": button("See all repositories", BUTTER, WINE, 236)}
    cards.update({f"tile-{k}": card(k, *v) for k, v in PROJECTS.items()})
    cards.update({f"tile-{k}-phone": card(k, *v, small=True) for k, v in PROJECTS.items()})
    for old in ASSETS.glob("*.svg"):
        old.unlink()
    for name, content in cards.items():
        (ASSETS / f"{name}.svg").write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
