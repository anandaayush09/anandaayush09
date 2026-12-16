"""Draw the profile graphics as SVG into assets/:  python scripts/build.py

Hallmark, custom. Idea: a product page per thing, after a sneaker shop: one flat colour,
a huge pale word, one object floating over it. The objects come from scripts/render.py.
Text is drawn as outlines from Haettenschweiler and Arial Narrow Bold (both ship with Windows).
"""
import base64
import math
import os
import struct
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"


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


# ---- tokens (OKLCH) ----------------------------------------------------------

INK, CREAM, WHITE = oklch(.22, .035, 40), oklch(.97, .02, 90), oklch(1, 0, 0)
LIME, TANGERINE, BUTTER = oklch(.84, .17, 122), oklch(.74, .17, 52), oklch(.86, .15, 88)
LEAF, ROSE = oklch(.50, .11, 150), oklch(.77, .11, 8)


# ---- letter outlines ------------------------------------------------------
class Font:
    def __init__(self, filename):
        dirs = [Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Windows/Fonts", Path("C:/Windows/Fonts"),
                Path.home() / "Library/Fonts", Path.home() / ".fonts", Path("/usr/share/fonts/truetype/quicksand")]
        path = next((d / filename for d in dirs if (d / filename).exists()), None)
        if not path:
            raise SystemExit(f"Font {filename} not found.")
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


TALL, BODY = Font("HATTEN.TTF"), Font("ARIALNB.TTF")


def t(x, y, s, size, fill, font=BODY, anchor="start", opacity=1):
    if anchor == "middle":
        x -= font.width(s, size) / 2
    elif anchor == "end":
        x -= font.width(s, size)
    faded = f' fill-opacity="{opacity}"' if opacity < 1 else ""
    return f'<path fill="{fill}"{faded} d="{font.path(s, x, y, size)}"/>'


def word(s, cx, base, width, opacity=.34):
    """The huge pale word behind the object."""
    size = width * 100 / TALL.width(s, 100)
    return t(cx, base, s, size, WHITE, TALL, "middle", opacity)


def floating(name, cx, cy, size, shadow_y):
    """A rendered object with its shadow on the floor."""
    data = base64.b64encode((ROOT / "scripts/renders" / f"{name}.webp").read_bytes()).decode()
    return (f'<ellipse class="shade" cx="{cx}" cy="{shadow_y}" rx="{size * .32:.0f}" ry="{size * .045:.0f}" fill="url(#shade)"/>'
            f'<g class="float"><image x="{cx - size / 2}" y="{cy - size / 2}" width="{size}" height="{size}" '
            f'href="data:image/webp;base64,{data}"/></g>')


def panel(w, h, ground, glow, alt, body, radius=22):
    """One flat colour, lit from where the object floats."""
    alt = alt.replace("&", "and").replace('"', "'")
    gx, gy = glow
    css = (".float,.shade{transform-box:fill-box;transform-origin:center}"
           ".float{animation:land 1.3s cubic-bezier(.22,1,.36,1) both}"
           ".shade{animation:shade 1.3s cubic-bezier(.22,1,.36,1) both}"
           "@keyframes land{from{transform:translateY(-30px) rotate(-12deg)}}"
           "@keyframes shade{from{transform:scale(.6)}}"
           "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{alt}">
<title>{alt}</title><style>{css}</style>
<defs>
<radialGradient id="glow" gradientUnits="userSpaceOnUse" cx="{gx}" cy="{gy}" r="{max(w, h) * .55:.0f}"><stop offset="0" stop-color="{WHITE}" stop-opacity=".3"/><stop offset="1" stop-color="{WHITE}" stop-opacity="0"/></radialGradient>
<radialGradient id="shade"><stop offset="0" stop-color="{INK}" stop-opacity=".38"/><stop offset="1" stop-color="{INK}" stop-opacity="0"/></radialGradient>
<clipPath id="clip"><rect width="{w}" height="{h}" rx="{radius}"/></clipPath>
</defs>
<g clip-path="url(#clip)"><rect width="{w}" height="{h}" fill="{ground}"/><rect width="{w}" height="{h}" fill="url(#glow)"/>
{body}</g>
</svg>
'''


# ---- the page ----------------------------------------------------------------
SWATCHES = (TANGERINE, BUTTER, LEAF, ROSE)  # the colours of the four projects below
ALT = "Aayush Anand. Agentic AI Developer and Energy Systems Engineer, IIT Bombay. I build LLM agents that check their own work."


def dots(x, y):
    return "".join(f'<circle cx="{x + i * 30}" cy="{y}" r="10" fill="{c}" stroke="{INK}" stroke-width="1.5"/>'
                   for i, c in enumerate(SWATCHES))


def hero():
    b = word("AAYUSH", 423, 388, 786)
    b += floating("loop", 560, 232, 390, 424)
    b += t(34, 56, "AAYUSH ANAND", 38, INK, TALL)
    b += t(812, 50, "Open to AI roles", 19, INK, anchor="end")
    b += t(34, 250, "AGENTIC AI DEVELOPER", 50, INK, TALL)
    b += t(34, 290, "& ENERGY SYSTEMS ENGINEER", 38, INK, TALL)
    b += t(34, 340, "I build LLM agents that", 20, INK) + t(34, 366, "check their own work.", 20, INK)
    b += t(34, 436, "IIT Bombay", 19, INK)
    b += dots(712, 430)
    return panel(846, 466, LIME, (560, 232), ALT, b)


def hero_phone():
    b = word("AAYUSH", 211, 262, 392)
    b += floating("loop", 214, 214, 320, 372)
    b += t(26, 48, "AAYUSH ANAND", 34, INK, TALL)
    b += t(26, 440, "AGENTIC AI DEVELOPER", 50, INK, TALL)
    b += t(26, 480, "& ENERGY SYSTEMS ENGINEER", 37, INK, TALL)
    b += t(26, 522, "I build LLM agents that check their own work.", 19, INK)
    b += t(26, 570, "IIT Bombay, open to AI roles", 18, INK) + dots(297, 564)
    return panel(423, 598, LIME, (214, 214), ALT, b)


PROJECTS = {
    "video": (TANGERINE, INK, "VIDEO", "VIDEO NARRATION", ("An AI avatar introduces", "a video’s key moments")),
    "solar": (BUTTER, INK, "SOLAR", "SOLAR-LPG COOKING", ("454 LPG cylinders a year", "for 14 dishes, no storage")),
    "rtm": (LEAF, CREAM, "PRICE", "RTM PRICE FORECAST", ("14.7% lower error", "than yesterday’s price")),
    "oil": (ROSE, INK, "CRUDE", "CRUDE OIL RISK", ("16–23% better than", "naive at 5 days")),
}


def card(key, small=False):
    ground, ink, back, title, lines = PROJECTS[key]
    b = word(back, 207, 214, 372)
    b += floating(key, 210, 144, 270, 262)
    if small:
        b += t(207, 336, title, min(58, 376 * 100 / TALL.width(title, 100)), ink, TALL, "middle")
        return panel(415, 366, ground, (210, 144), f"{title.capitalize()}: {' '.join(lines)}", b)
    b += t(24, 324, title, 40, ink, TALL)
    for i, line in enumerate(lines):
        b += t(24, 354 + i * 24, line, 19, ink)
    return panel(415, 398, ground, (210, 144), f"{title.capitalize()}: {' '.join(lines)}", b)


def main():
    ASSETS.mkdir(exist_ok=True)
    files = {"hero": hero(), "hero-phone": hero_phone()}
    for key in PROJECTS:
        files[f"card-{key}"] = card(key)
        files[f"card-{key}-phone"] = card(key, small=True)
    for old in ASSETS.glob("*.svg"):
        old.unlink()
    for name, content in files.items():
        (ASSETS / f"{name}.svg").write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
