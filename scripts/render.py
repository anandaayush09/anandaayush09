"""Render the five floating objects to scripts/renders/*.webp:  python scripts/render.py

A small ray marcher (needs numpy and Pillow). Run it only when an object or its colour changes;
build.py reads the finished files.
"""
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent / "renders"
F = np.float32

CREAM, INK, TOMATO = (.95, .92, .84), (.10, .055, .045), (.93, .24, .11)


def lin(c):
    return np.array(c, F) ** 2.2


def length(v):
    return np.sqrt((v * v).sum(-1))


def rot(x=0, y=0, z=0):
    """Rotation matrix from degrees."""
    a, b, c = np.radians((x, y, z))
    rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    rz = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return (rz @ rx @ ry).astype(F)


# ---- shapes: each returns the distance from points p (N, 3) ------------------
def sphere(c, r):
    return lambda p: length(p - np.array(c, F)) - r


def box(c, half, r, turn=None):
    def f(p):
        q = p - np.array(c, F)
        if turn is not None:
            q = q @ turn
        q = np.abs(q) - (np.array(half, F) - r)
        return length(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r
    return f


def disc(c, radius, half, r):
    """A rounded coin facing the camera."""
    def f(p):
        q = p - np.array(c, F)
        d = np.stack((length(q[:, :2]) - radius + r, np.abs(q[:, 2]) - half + r), -1)
        return np.minimum(d.max(-1), 0) + length(np.maximum(d, 0)) - r
    return f


def triangle(c, size, half, r):
    """A rounded play triangle, extruded towards the camera."""
    normals = [np.array((np.cos(a), np.sin(a)), F) for a in np.radians((180, 60, -60))]

    def f(p):
        q = p - np.array(c, F)
        d2 = np.max([q[:, :2] @ n for n in normals], axis=0) - size / 2 + r
        d = np.stack((d2, np.abs(q[:, 2]) - half + r), -1)
        return np.minimum(d.max(-1), 0) + length(np.maximum(d, 0)) - r
    return f


def arc(radius, thick, half_angle, middle):
    """Part of a ring: `half_angle` degrees either side of the direction `middle`."""
    s, c = np.sin(np.radians(half_angle)), np.cos(np.radians(half_angle))
    turn = rot(z=middle - 90)

    def f(p):
        q = p @ turn
        x, y = np.abs(q[:, 0]), q[:, 1]
        k = np.where(c * x > s * y, x * s + y * c, np.sqrt(x * x + y * y))
        return np.sqrt(np.maximum((q * q).sum(-1) + radius ** 2 - 2 * radius * k, 0)) - thick
    return f


def cone(a, b, ra, rb):
    """A tapered capsule from a to b."""
    a, b = np.array(a, F), np.array(b, F)
    ba = b - a
    l2 = ba @ ba
    rr = ra - rb
    a2 = l2 - rr * rr

    def f(p):
        pa = p - a
        y = pa @ ba
        z = y - l2
        x2 = ((pa * l2 - ba * y[:, None]) ** 2).sum(-1)
        y2, z2 = y * y * l2, z * z * l2
        k = np.sign(rr) * rr * rr * x2
        d = (np.sqrt(np.maximum(x2 * a2 / l2, 0)) + y * rr) / l2 - ra
        d = np.where(np.sign(y) * a2 * y2 < k, np.sqrt(x2 + y2) / l2 - ra, d)
        return np.where(np.sign(z) * a2 * z2 > k, np.sqrt(x2 + z2) / l2 - rb, d)
    return f


def point(a, b, ra, r):
    """A cone with a flat, rounded base of radius ra at a and its point at b."""
    a, b = np.array(a, F), np.array(b, F)
    axis = b - a
    h = np.linalg.norm(axis)
    axis /= h
    side = np.array((h, ra - r), F) / np.hypot(h, ra - r)

    def f(p):
        pa = p - a
        y = pa @ axis
        x = np.sqrt(np.maximum((pa * pa).sum(-1) - y * y, 0))
        d = np.maximum(x * side[0] + (y - h) * side[1], -y)
        return d - r
    return f


def dish(c, radius, depth, thick, turn):
    """A shallow bowl, like a solar cooker."""
    def f(p):
        q = (p - np.array(c, F)) @ turn
        shell = np.abs(length(q - np.array((0, radius, 0), F)) - radius) - thick
        return np.maximum(shell, q[:, 1] - depth)
    return f


# ---- the objects -------------------------------------------------------------
def scenes():
    at = lambda deg, r=.82: np.array((r * np.cos(np.radians(deg)), r * np.sin(np.radians(deg)), 0))
    end = at(96)
    tangent = np.array((np.sin(np.radians(96)), -np.cos(np.radians(96)), 0))
    bars = [box((x, -.95 + h, 0), (.25, h, .25), .2) for x, h in ((-.66, .48), (0, .74), (.66, 1.02))]
    return {
        # the hero: a retry arrow closing on the thing it checks
        "loop": (rot(-18, -24, -6), [(arc(.82, .24, 130, 226), CREAM), (point(end, end + tangent * .72, .4, .07), INK),
                                     (sphere(at(30, .86), .21), TOMATO)]),
        "video": (rot(-10, -26, -7), [(disc((0, 0, 0), 1.02, .26, .2), CREAM), (triangle((.08, 0, .3), .84, .16, .09), INK)]),
        "solar": (rot(4, -18, 0), [(dish((0, -.7, 0), 1.12, .56, .07, rot(34, 0, -10)), CREAM),
                                   (sphere((.34, .5, .1), .46), TOMATO), (sphere((-.46, .86, 0), .13), CREAM)]),
        "rtm": (rot(-14, -34, 0), [(bars[0], CREAM), (bars[1], CREAM), (bars[2], INK), (sphere((-.66, .42, 0), .19), TOMATO)]),
        "oil": (rot(0, 0, -22), [(cone((0, -.34, 0), (0, 1.02, 0), .72, .05), INK), (sphere((.86, -.72, .2), .2), CREAM)]),
    }


# ---- the ray marcher ---------------------------------------------------------
def render(turn, parts, ground, size):
    ys, xs = np.mgrid[0:size, 0:size].astype(F)
    u, v = (xs + .5) / size * 2 - 1, 1 - (ys + .5) / size * 2
    eye = np.array((0, 0, 6), F)
    rd = np.stack((u * 1.38, v * 1.38, np.full_like(u, -6)), -1).reshape(-1, 3)
    rd /= length(rd)[:, None]

    def dist(p):
        q = p @ turn  # world to object space
        return np.min([f(q) for f, _ in parts], axis=0).astype(F)

    def march(origin, direction, idx, steps, far, start=0):
        t = np.full(len(idx), start, F)
        soft = np.ones(len(idx), F)
        live = np.arange(len(idx))
        hit = np.zeros(len(idx), bool)
        for _ in range(steps):
            d = dist(origin[live] + direction[live] * t[live, None])
            hit[live[d < .0015]] = True
            soft[live] = np.minimum(soft[live], np.clip(7 * d / np.maximum(t[live], .05), 0, 1))
            keep = (d >= .0015) & (t[live] < far)
            t[live] += np.maximum(d, .004) * .85
            live = live[keep]
            if not len(live):
                break
        return t, hit, soft

    origin = np.broadcast_to(eye, rd.shape)
    t, hit, _ = march(origin, rd, np.arange(len(rd)), 130, 12)
    idx = np.nonzero(hit)[0]
    p = eye + rd[idx] * t[idx, None]

    e = .0015
    k = np.array(((1, -1, -1), (-1, -1, 1), (-1, 1, -1), (1, 1, 1)), F)
    n = sum(v_[None, :] * dist(p + v_ * e)[:, None] for v_ in k)
    n /= np.maximum(length(n), 1e-9)[:, None]

    nearest = np.argmin([f(p @ turn) for f, _ in parts], axis=0)
    albedo = np.array([lin(c) for _, c in parts])[nearest]

    def toward(d):
        d = np.array(d, F)
        return d / np.linalg.norm(d)

    key, fill = toward((-.55, .75, .55)), toward((.8, .1, .35))
    _, blocked, soft = march(p + n * .03, np.broadcast_to(key, p.shape), idx, 90, 4, .02)
    shadow = np.where(blocked, 0, soft * soft * (3 - 2 * soft))
    occlusion = np.ones(len(p), F)
    for step in (.06, .14, .28):
        occlusion -= np.clip(step - dist(p + n * step), 0, None) * (.9 / (1 + step * 6))
    occlusion = np.clip(occlusion, .25, 1)

    bounce = lin(ground)
    sky = np.array((.92, .93, .95), F)
    mix = ((n[:, 1] + 1) / 2)[:, None]
    ambient = (bounce * (1 - mix) + sky * mix) * .52 * occlusion[:, None]
    diffuse = np.clip(n @ key, 0, None) * shadow * .72 + np.clip(n @ fill, 0, None) * .2
    view = -rd[idx]
    half = view + key
    half /= length(half)[:, None]
    gloss = np.clip((n * half).sum(-1), 0, None) ** 70 * shadow * .55
    rim = (1 - np.clip((n * view).sum(-1), 0, 1)) ** 4 * .35
    colour = albedo * (ambient + diffuse[:, None]) + gloss[:, None] + rim[:, None] * (bounce * .6 + .25)

    image = np.zeros((size * size, 4), F)
    image[idx, :3] = np.clip(colour, 0, 1) ** (1 / 2.2)
    image[idx, 3] = 1
    return Image.fromarray((image.reshape(size, size, 4) * 255).round().astype(np.uint8), "RGBA")


# each object is lit with the colour of the card it floats on
JOBS = {"loop": ((.73, .87, .36), 640), "video": ((.98, .56, .24), 440), "solar": ((.98, .80, .27), 440),
        "rtm": ((.16, .46, .26), 440), "oil": ((.95, .62, .66), 440)}


def main():
    OUT.mkdir(exist_ok=True)
    for name, (turn, parts) in scenes().items():
        ground, size = JOBS[name]
        image = render(turn, parts, ground, size * 2).resize((size, size), Image.LANCZOS)
        image.save(OUT / f"{name}.webp", quality=88, method=6)
        print(name, (OUT / f"{name}.webp").stat().st_size)


if __name__ == "__main__":
    main()
