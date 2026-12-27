"""Axe-Taker: the Warrior's trophy from Grimrok, the goblin chief (docs/zespol/postac/BRIEF-STROJE-BOSSOW.md).

The witch hunter's coat and steel without the hat and the capelet, in rust, hide and bone. The ornament: a horned boar skull on
a rusty plate over the left shoulder, the chief's axe across the back with his torn banner tied to it.
NAG_WODZ=a draws the other direction that was tried: the banner on a pole with a crossbar, no axe."""

import math
import os

import numpy as np

from PIL import Image, ImageDraw

import barwniki as D
from nagrody import Ornament, fbm, grid, noise, step
from nagrody_stroje import line, poly, swatch

L = D.hex_lin
RUST, RUST_L, IRON, IRON_L = "#6B4A2C", "#8E6636", "#4A433B", "#8D8374"
HIDE, MOSS, MOSS_D, BONE, OCHRE, DARK = "#5E432E", "#4F5A2A", "#2E3618", "#E6DABA", "#C08A2C", "#1D1612"


def rusted(c, p, amount=1.0, seed=0, scale=2.4):
    """Rust over iron `c` at the points `p`: big ochre brown blots (never red: red blots read as blood), dark pits."""
    n, m = fbm(p, scale, seed, 4), fbm(p, scale * 4, seed + 5, 3)
    k = (amount * step(0.40, 0.58, n + 0.25 * (m - 0.5)))[..., None]
    c = c * (1 - k) + L(RUST) * (0.55 + 1.0 * m)[..., None] * k
    k = (0.8 * amount * step(0.60, 0.72, n + 0.3 * (m - 0.5)))[..., None]
    c = c * (1 - k) + L(RUST_L) * (0.6 + 0.8 * m)[..., None] * k
    return c * (1 - 0.65 * step(0.62, 0.74, fbm(p, scale * 3, seed + 9, 3)))[..., None]


def slashes(d, w, h, ink, x0, y0, x1, y1, gap, wide, n=3):
    """The chief's sign: three slanting strokes, thick in the middle, ragged at the ends."""
    rng = np.random.default_rng(3)
    for i in range(n):
        o = (i - (n - 1) / 2) * gap
        a, b = np.array([x0 + o, y0 + 0.04 * rng.uniform(-1, 1)]), np.array([x1 + o, y1 + 0.05 * rng.uniform(-1, 1)])
        q = np.array([b[1] - a[1], a[0] - b[0]])
        q /= np.linalg.norm(q)
        t = np.linspace(0, 1, 13)
        k = wide / 2 * np.clip(np.sin(np.pi * (0.13 + 0.80 * t)), 0, 1) ** 0.6
        up = [tuple(a + (b - a) * s + q * r * rng.uniform(0.82, 1.1)) for s, r in zip(t, k)]
        dn = [tuple(a + (b - a) * s - q * r * rng.uniform(0.82, 1.1)) for s, r in zip(t, k)]
        poly(d, up + dn[::-1], w, h, ink)


def scrap(plates):
    """Sheets of scrap iron nailed over each other: [(corners, colour)], a dark gap round each, rivets at the corners."""
    def f(d, w, h):
        for pts, col in plates:
            c = np.mean(pts, 0)
            poly(d, [tuple(c + (np.array(q) - c) * 1.05 + (0, 0.012)) for q in pts], w, h, DARK)
            poly(d, pts, w, h, IRON_L)
            poly(d, [tuple(c + (np.array(q) - c) * 0.95) for q in pts], w, h, col)
            for q in pts:
                x, y = c + (np.array(q) - c) * 0.80
                for r, k in ((0.026, DARK), (0.019, "#B4A48C")):
                    d.ellipse((x * w - r * w, y * h - r * w, x * w + r * w, y * h + r * w), fill=k)
    return f


def paint(p):
    coat, steel = ["L2_Plaszcz"], ["L3_Pancerz"]
    p.heal(coat, (-0.24, 0.24, -0.75, 0.12), "front")  # the order's sun on the front panel
    p.swap(coat, [("#3A3836 #232120 #67625C #4B423C", "*" + HIDE), ("#732325 #401518 #83413B", "#434C24"), ("#7F8386 #565A5F", "#B79A62"),
                  ("#A5834A #C9A866", BONE)], g=1.15)
    p.swap(["L1_Spodnie"], [("#4C443E", "#4A3826"), ("#CFC6B0 #978C74", "#4F5828")])
    p.swap(steel, [("#80868D #9AA0A6 #3A3D42 #5C6066 #B9BFC5", "#6A5B50"), ("#A5834A #C9A866 #5E4A28", BONE), ("#40302A #523B2D #75604F", "#573E27"), ("#732325 #8E2B26", DARK)], g=1.1)
    p.mend([(x - 21, y - 21, x + 21, y + 21) for x in (553, 615, 677) for y in (482, 545)])  # the suns on the book
    p.swap(["L4_Pas"], [("#40302A #261B17 #75604F #523B2D", "#553D26"), ("#5A2A22 #8A5440 #732325", "#5E5230"), ("#A5834A #C9A866 #5E4A28", "#A89468"), ("#80868D #A6ACB2 #8B9198", "#75604A"),
                        ("#9DB4BC #7FA9B4", "#D8CBA6"), ("#8E2B26", OCHRE), ("#C2B492 #CFC6B0", "#CDBF98")])
    p.swap(["L6_Buty"], [("#352A26 #3B2E29 #4A382F #46332A #7D6F5E", "#4E3522"), ("#80868D #8B9198", "#786046")], g=1.1)

    # every plate eaten by rust, its rims rubbed
    y = D.lum(p.c)
    on = p.pl.of(*steel) * step(0.15, 0.40, p.metal)
    p.lay(rusted(p.c, p.P, 1.0, 3, 2.2) * (0.55 + 0.45 * np.clip(y / 0.12, 0.3, 2.2))[..., None], on)
    # the breastplate patched together from three sheets, one of them painted
    p.flat(steel, (-0.75, 0.75, 0.55, 1.62), "front")
    p.crest(steel, (-0.74, 0.74, 0.42, 1.66), scrap([(((0.04, 0.10), (0.52, 0.04), (0.60, 0.50), (0.02, 0.56)), "#674A2E"), (((0.50, 0.12), (0.97, 0.08), (0.96, 0.62), (0.56, 0.56)), "#564C41"),
                                                     (((0.10, 0.52), (0.90, 0.60), (0.84, 0.93), (0.14, 0.95)), "#775634")]), 0.7, side="front")
    # and the back of the coat the same, for what the banner leaves free
    p.flat(coat, (-0.80, 0.80, 0.42, 1.75))
    p.crest(coat, (-0.80, 0.80, 0.40, 1.74), scrap([(((0.05, 0.08), (0.55, 0.03), (0.52, 0.55), (0.03, 0.50)), "#5C4E41"), (((0.50, 0.06), (0.96, 0.12), (0.97, 0.58), (0.48, 0.52)), "#74532F"),
                                                    (((0.08, 0.50), (0.93, 0.56), (0.88, 0.95), (0.12, 0.93)), "#62482F")]), 0.7)
    grain = p.pl.of(*coat, *steel) * step(0.38, 0.5, p.z) * step(0.80, 0.70, np.abs(p.x))
    p.shade(0.55, grain * step(0.56, 0.72, fbm(p.P, 6, 12, 4)))

    # the chief's war paint on the left sleeve: bone and ochre
    arm = p.pl.of(*coat) * step(0.80, 0.86, p.x) * step(0.42, 0.52, p.z)
    k = (p.z - 0.62 - 0.30 * p.y + 0.05 * (fbm(p.P, 7, 4) - 0.5)) / 0.21
    worn = 0.95 - 0.5 * step(0.58, 0.72, fbm(p.P, 8, 6))
    band = step(0.0, 0.08, k % 1) * step(0.66, 0.58, k % 1) * step(0.0, 0.05, k) * step(5.0, 4.9, k)
    p.lay(np.where((np.floor(k) % 2 == 0)[..., None], L(BONE), L(OCHRE)) * (0.75 + 0.4 * fbm(p.P, 14, 2))[..., None], arm * band * worn)

    # the coat's tails: a row of big painted teeth over the hem, mud under it
    tail = p.pl.of(*coat) * step(0.05, -0.05, p.z) * (D.lum(p.old) < 0.10)
    round_ = np.arctan2(p.x, p.y) / (2 * np.pi) * 18
    tooth = np.abs(round_ % 1 - 0.5) * 2  # 1 between the teeth
    h = (p.z + 1.42) / 0.52
    n = 0.12 * (fbm(p.P, 9, 8) - 0.5)
    p.shade(0.45, tail * step(-0.02, -0.20, h))
    p.lay(L(BONE) * (0.7 + 0.45 * fbm(p.P, 12, 3))[..., None], tail * p.m * step(0.0, 0.05, h + n) * step(0.04, -0.04, h + tooth * 1.0 - 0.95 + n) * 0.92)
    p.lay(L(OCHRE) * 0.9, tail * p.m * step(0.05, 0.02, np.abs(p.z + 1.49 + n * 0.3)) * 0.9)
    p.shade(0.6, p.pl.of("L6_Buty") * step(0.45, 0.65, fbm(p.P, 5, 7, 4)))
    # linen wound round the boots
    k = (p.z + 1.25 + 0.25 * p.y) / 0.13
    p.lay(L("#B7A67C") * (0.6 + 0.6 * noise(p.P, 20, 1))[..., None], p.pl.of("L6_Buty") * step(-1.75, -1.65, p.z) * step(-1.0, -1.1, p.z) * step(0.0, 0.08, k % 1) * step(0.75, 0.65, k % 1) * 0.85)


def unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def curve(a, b, c, d, n):
    """n + 1 points of a Bezier curve."""
    a, b, c, d = (np.array(q, float) for q in (a, b, c, d))
    return [a * (1 - t) ** 3 + 3 * b * t * (1 - t) ** 2 + 3 * c * t * t * (1 - t) + d * t**3 for t in np.linspace(0, 1, n + 1)]


def plate(o):
    """The rusty shoulder plate: a dome with a turned up rim, a torn moss fringe under it."""
    c, r = np.array([0.90, 0.0, 1.30]), np.array([0.52, 0.56, 0.58])
    n = 12
    rings = []
    for el, grow in ((-6, 1.10), (6, 1.0), (32, 1.0), (60, 1.0)):
        e = math.radians(el)
        rings.append([c + r * grow * (math.cos(e) * math.cos(k * 2 * math.pi / n), math.cos(e) * math.sin(k * 2 * math.pi / n), math.sin(e)) for k in range(n)])
    top = c + (0, 0, r[2])
    v = (0.0, 0.12, 0.45, 0.78)
    for k in range(n):
        j = (k + 1) % n
        if k in (5, 6):  # against the neck and the breastplate: nothing sees it
            continue
        for i in range(3):
            o.face([rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]], "blacha", [(k / n, v[i]), ((k + 1) / n, v[i]), ((k + 1) / n, v[i + 1]), (k / n, v[i + 1])])
        o.face([rings[3][k], rings[3][j], top], "blacha", [(k / n, v[3]), ((k + 1) / n, v[3]), ((k + 0.5) / n, 1)])
        a, b = rings[0][k], rings[0][j]  # the fringe
        m = (a + b) / 2
        out = (m - c) * (1, 1, 0)
        o.both([a - out * 0.06, b - out * 0.06, m + out * 0.05 + (0, 0, -(0.40 if k % 2 else 0.27))], "strzep", [(0, 1), (1, 1), (0.5, 0)])


def skull(o):
    """A boar's skull in profile from behind and from the front: the snout out over the arm, two great horns up."""
    a, d = np.array([0.66, 0.02, 2.12]), unit((0.86, 0, -0.42))
    up, s = np.array([-d[2], 0, d[0]]), np.array([0, 1.0, 0])
    n = 10
    prof = ((0.00, 0.17, 0.12, 0.14), (0.12, 0.30, 0.25, 0.20), (0.32, 0.35, 0.27, 0.22), (0.47, 0.25, 0.19, 0.20), (0.70, 0.18, 0.13, 0.15), (0.92, 0.17, 0.12, 0.12), (1.00, 0.12, 0.08, 0.08))
    rings = []
    for t, w, hi, lo in prof:
        rings.append([a + d * t + s * w * math.sin(q) + up * (hi if math.cos(q) > 0 else lo) * math.cos(q) for q in np.arange(n) * 2 * np.pi / n])
    for i in range(len(prof) - 1):
        for k in range(n):
            j = (k + 1) % n
            va, vb = prof[i][0], prof[i + 1][0]
            f, uv = [rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]], [(k / n, va), ((k + 1) / n, va), ((k + 1) / n, vb), (k / n, vb)]
            nn = np.cross(f[1] - f[0], f[2] - f[0])
            if nn @ ((f[0] + f[2]) / 2 - a - d * (va + vb) / 2) < 0:
                f, uv = f[::-1], uv[::-1]
            o.face(f, "czaszka", uv)
    for ring, sg, v in ((rings[0], -1, 0.03), (rings[-1], 1, 0.98)):
        flip = np.cross(ring[1] - ring[0], ring[2] - ring[0]) @ d * sg < 0
        o.face(ring[::-1] if flip else ring, "czaszka", [(k / n, v) for k in range(n)])
    at = lambda t, side, h: a + d * t + s * side + up * h  # noqa: E731
    for q in (1, -1):
        # the brow over the eye, the tusk, the horn
        o.tube([at(0.24, 0.33 * q, 0.07), at(0.42, 0.30 * q, 0.15), at(0.60, 0.16 * q, 0.14)], [0.05, 0.075, 0.03], 5, "rog", v0=0.45, v1=0.6)
        b = at(0.80, 0.14 * q, -0.06)
        o.tube(curve(b, b + d * 0.16 + s * 0.20 * q - up * 0.02, b + d * 0.32 + s * 0.24 * q + up * 0.22, b + d * 0.20 + s * 0.20 * q + up * 0.50, 4), [0.075, 0.075, 0.062, 0.042, 0], 6, "rog", caps=False, v0=0.35)
        b = at(0.12, 0.20 * q, 0.10)
        # both lean out, clear of a woman's braids; the back one further, so both show from behind
        mid, tip = (0.66, 0.60) if q > 0 else (0.54, 0.35)
        path = curve(b, b + (0.05, 0.40 * q, 0.06), b + (mid, 0.55 * q, 0.40), b + (tip, 0.42 * q, 1.00), 6)
        o.tube(path, [0.150, 0.146, 0.130, 0.110, 0.084, 0.050, 0], 7, "rog", caps=False)


def cloth(o, worn, top, drops, tile, sway=0.05, clear=0.07):
    """The torn banner hanging from the points `top`; `drops`: how long each strip is; its back seen too."""
    n = len(top)
    rows = 3
    long = max(drops)
    g = []
    for i, (q, dr) in enumerate(zip(top, drops)):
        col = []
        for r in range(rows + 1):
            z = q[2] - dr * r / rows
            x = q[0]
            yy = q[1] + sway * (r / rows) * (-1) ** i + 0.03 * r / rows
            for k in (-0.12, 0, 0.12):
                w = worn.back(x + k, z)
                if w is not None and w[1] < 1.2:
                    yy = max(yy, w[1] + clear)
            col.append(np.array([x, yy, z]))
        for r in range(1, rows + 1):  # it hangs: never back in under what holds it out above
            col[r][1] = max(col[r][1], col[r - 1][1] - 0.05)
        g.append(col)
    x0, x1 = top[0][0], top[-1][0]
    z1 = max(q[2] for q in top)
    z0 = min(q[2] - dr for q, dr in zip(top, drops))
    uv = lambda q: ((x0 - q[0]) / (x0 - x1), (q[2] - z0) / (z1 - z0))  # noqa: E731
    for i in range(n - 1):
        for r in range(rows):
            f = [g[i][r], g[i][r + 1], g[i + 1][r + 1], g[i + 1][r]]
            o.both(f, tile, [uv(q) for q in f])
    return long


def axe(o, worn):
    """The chief's axe across the back, its notched blade beyond the right shoulder; returns points along the haft."""
    y = 0.74
    a, b = np.array([0.66, y + 0.04, 0.24]), np.array([-0.94, y + 0.16, 2.62])
    d = unit(b - a)
    e = np.array([-d[2], 0, d[0]])  # out from the head, over the right shoulder
    e = e if e[0] < 0 else -e
    n = np.linalg.norm(b - a)
    at = lambda t: a + (b - a) * t + (0, 0, 0.02 * math.sin(t * 9))  # noqa: E731
    o.tube([at(t) for t in (0, 0.03, 0.3, 0.6, 0.9, 1.0)], [0.085, 0.066, 0.060, 0.066, 0.070, 0.060], 7, "drewno")
    o.tube([at(1.0) - d * 0.02, at(1.0) + d * 0.10, at(1.0) + d * 0.42], [0.085, 0.080, 0], 6, "zelazo", caps=False)
    c = at(0.84)
    o.tube([c - d * 0.25, c - d * 0.22, c + d * 0.22, c + d * 0.25], [0.10, 0.125, 0.125, 0.10], 8, "zelazo")
    # the blade: a thick sheet drawn out to an edge all round, bites out of it
    pts = [(0.06, 0.20), (0.34, 0.34), (0.56, 0.66), (0.74, 0.46), (0.83, 0.24), (0.74, 0.17), (0.88, 0.08), (0.88, -0.18), (0.82, -0.36), (0.72, -0.36), (0.74, -0.52), (0.58, -0.80), (0.44, -0.50), (0.30, -0.30), (0.06, -0.20)]
    pts = [(q[0] * 1.12, q[1] * 1.08) for q in pts]
    mid = np.array([0.40, 0.0])
    p3 = lambda q, h: c + e * q[0] + d * q[1] + np.array([0, h, 0])  # noqa: E731
    uv = lambda q: (q[0] / 1.0, (q[1] + 0.88) / 1.62)  # noqa: E731
    inner = [(mid + (np.array(q) - mid) * 0.80) if q[0] > 0.1 else np.array(q) for q in pts]
    k = len(pts)
    for h in (0.055, -0.055):
        m, m_uv = p3((0.40, 0.0), h * 1.15), uv((0.40, 0.0))
        for i in range(k):
            j = (i + 1) % k
            for f, u in (([m, p3(inner[i], h), p3(inner[j], h)], [m_uv, uv(inner[i]), uv(inner[j])]),
                         ([p3(inner[i], h), p3(pts[i], 0), p3(pts[j], 0), p3(inner[j], h)], [uv(inner[i]), uv(pts[i]), uv(pts[j]), uv(inner[j])])):
                if i == k - 1 and len(f) == 4:
                    continue
                nn = np.cross(f[1] - f[0], f[2] - f[0])
                if nn[1] * h < 0:
                    f, u = f[::-1], u[::-1]
                o.face(f, "topor", u)
    # the back spike, a bone fang lashed under the head
    o.tube([c - e * 0.08, c - e * 0.17, c - e * 0.27 - d * 0.10 + (0, 0.05, 0)], [0.085, 0.065, 0], 6, "zelazo", caps=False)
    for t in (0.70, 0.735, 0.08):
        o.tube([at(t) - d * 0.03, at(t) + d * 0.03], 0.085, 7, "lina", caps=False)
    return at, n


def pole(o, worn):
    """The other direction: an upright pole with a crossbar."""
    a, b = np.array([-0.42, 0.72, 0.1]), np.array([-0.62, 0.78, 3.05])
    at = lambda t: a + (b - a) * t  # noqa: E731
    o.tube([at(t) for t in (0, 0.5, 1)], [0.08, 0.07, 0.06], 7, "drewno")
    o.tube([b, b + (0, 0, 0.08), b + (0, 0, 0.42)], [0.10, 0.09, 0], 6, "zelazo", caps=False)
    l, r = np.array([0.62, 0.80, 1.98]), np.array([-1.12, 0.80, 2.10])
    o.tube([l, r], 0.06, 6, "drewno")
    for q, s in ((l, 1), (r, -1)):
        o.tube(curve(q, q + (0.15 * s, 0, 0), q + (0.28 * s, 0, 0.1), q + (0.26 * s, 0, 0.42), 4), [0.09, 0.085, 0.07, 0.04, 0], 6, "rog", caps=False, v0=0.3)
    return lambda t: l + (r - l) * t


def ornament(worn):
    o = Ornament()
    o.sharp = 48
    other = os.environ.get("NAG_WODZ") == "a"
    plate(o)
    skull(o)
    if other:
        at = pole(o, worn)
        top = [at(t) for t in (0.06, 0.22, 0.38, 0.54, 0.70, 0.86)]
        cloth(o, worn, top, [1.35, 1.85, 1.45, 2.0, 1.5, 1.75], "sztandar")
    else:
        at, _ = axe(o, worn)
        top = [at(t) + (0, 0.02, -0.02) for t in (0.06, 0.195, 0.33, 0.465, 0.60, 0.735)]
        cloth(o, worn, top, [0.50, 1.02, 0.98, 1.78, 1.62, 1.98], "sztandar")
    # the rope across the breast, the chief's painted disc where the order's sun was
    path = [worn.top(0.50, 0.10, 0.05), worn.top(0.50, -0.16, 0.05)] + [worn.front(x, z, 0.045) for x, z in ((0.46, 1.52), (0.32, 1.36), (0.16, 1.22), (-0.16, 0.90), (-0.36, 0.68), (-0.56, 0.52))]
    o.tube([q for q in path if q is not None], 0.055, 5, "lina", v1=1)
    f = min(worn.front(x, z)[1] for x in (-0.1, 0, 0.1) for z in (1.0, 1.1, 1.2))
    c = np.array([0.0, f - 0.05, 1.10])
    n = 12
    rim = [[c + (math.cos(k * 2 * math.pi / n) * r, h, math.sin(k * 2 * math.pi / n) * r) for k in range(n)] for r, h in ((0.31, 0.10), (0.31, 0.0), (0.26, -0.035))]
    for k in range(n):
        j = (k + 1) % n
        o.face([rim[0][k], rim[0][j], rim[1][j], rim[1][k]], "zelazo", [(0, 0), (0.3, 0), (0.3, 0.3), (0, 0.3)])
        o.face([rim[1][k], rim[1][j], rim[2][j], rim[2][k]], "zelazo", [(k / n, 0.4), ((k + 1) / n, 0.4), ((k + 1) / n, 0.7), (k / n, 0.7)])
    o.face(rim[2], "tarcza", [(0.5 + 0.5 * math.cos(k * 2 * math.pi / n), 0.5 + 0.5 * math.sin(k * 2 * math.pi / n)) for k in range(n)])
    return o, TILES


# ---------------------------------------------------------------------------------------------------------------
# the swatches


def ink(w, h, draw):
    """`draw` as a mask 0..1, smooth."""
    im = Image.new("L", (w * 4, h * 4), 0)
    draw(ImageDraw.Draw(im), w * 4, h * 4)
    return (np.asarray(im.resize((w, h), Image.LANCZOS)) / 255.0)[..., None]


def bone_skin(w, h):
    """The skull: u round it (0 its crown, 0.25 and 0.75 its sides), v from the nape to the snout."""
    u, v, q = grid(w, h)
    n = fbm(q * (7, 5, 1), 1.0, 2, 4)
    c = L(BONE) * (0.62 + 0.62 * n)[..., None]
    c = c * (1 - 0.55 * step(0.30, 0.50, np.minimum(u, 1 - u)))[..., None]  # dark towards the jaw
    c = c * (1 - 0.45 * step(0.14, 0.0, v))[..., None]
    side = np.minimum(u, 1 - u)
    hole = np.maximum(step(1.08, 0.88, np.hypot((side - 0.215) / 0.085, (v - 0.47) / 0.105)), step(1.1, 0.8, np.hypot((side - 0.10) / 0.055, (v - 0.90) / 0.075)))
    rim = step(1.75, 1.1, np.hypot((side - 0.215) / 0.085, (v - 0.47) / 0.105))
    c = c * (1 - 0.35 * rim)[..., None]
    teeth = step(0.55, 0.60, v) * step(0.30, 0.315, side) * step(0.40, 0.385, side)
    c = c * (1 - teeth)[..., None] + (teeth * np.where(np.abs((v * 16) % 1 - 0.5) < 0.36, 1.0, 0.0))[..., None] * L(BONE) * 0.95
    crack = step(0.012, 0.004, np.abs(u - 0.02 - 0.05 * np.sin(v * 21) * (v < 0.4))) * (v < 0.42)
    c = c * (1 - 0.6 * crack)[..., None]
    k = np.maximum(hole, 0)[..., None]
    return c * (1 - k) + L("#120C09") * k


def horn(w, h):
    u, v, q = grid(w, h)
    n = fbm(q * (10, 3, 1), 1.0, 4, 4)
    t = step(0.0, 0.42, v)[..., None]
    c = (L("#5A4330") * (1 - t) + L("#EADFC0") * t) * (0.65 + 0.6 * n)[..., None]
    c = c * (1 - 0.40 * step(0.7, 1.0, np.sin(v * 70)) * step(0.62, 0.45, v))[..., None]
    k = (step(0.13, 0.11, v))[..., None]  # a rope round its root
    return c * (1 - k) + L("#A88A58") * (0.35 + 0.8 * np.abs(np.sin((v * 26 + u * 4) * math.pi)))[..., None] * k


def rust(w, h):
    u, v, q = grid(w, h)
    c = rusted(L(IRON) * (0.7 + 0.7 * fbm(q * (9, 9, 1), 1.0, 1))[..., None], q * (2.6, 2.6, 1), 1.0, 2, 1.6)
    c = c * (1 + 1.0 * step(0.10, 0.03, v))[..., None]
    c = c * (1 - 0.6 * step(0.02, 0.005, np.abs(v - 0.14)))[..., None]
    r = np.hypot(((u * 12) % 1 - 0.5) / 12 * w, (v - 0.21) * h) / (w / 160)
    return np.where((r < 4)[..., None], L("#C2B094") * (0.6 + 0.12 * (4 - r))[..., None], c * (1 - 0.6 * step(7, 4, r))[..., None])


def blade(w, h):
    """The axe: dark iron, a clean ground edge, ochre rust only by the socket and its rivets, a few pits and scratches."""
    u, v, q = grid(w, h)
    c = L("#5A524A") * (0.78 + 0.44 * fbm(q * (4, 9, 1), 1.0, 7))[..., None]
    far = np.hypot(u - 0.02, v - 0.54)
    rivets = ((0.17, 0.44), (0.17, 0.64), (0.33, 0.54))
    near = np.min([np.hypot(u - x, (v - y) * 1.6) for x, y in rivets], 0)
    k = 0.25 * np.maximum(step(0.24, 0.10, u), step(0.11, 0.04, near)) * step(0.22, 0.42, fbm(q * (7, 10, 1), 1.0, 6))
    c = c * (1 - k[..., None]) + L("#7A5A34") * k[..., None]

    def marks(d, W, H):
        for pts in (((0.40, 0.36), (0.55, 0.43), (0.61, 0.42)), ((0.36, 0.71), (0.50, 0.66), (0.57, 0.69))):
            d.line([(x * W, (1 - y) * H) for x, y in pts], fill=255, width=round(W * 0.014))
        for x, y, r in ((0.47, 0.55, 0.030), (0.52, 0.29, 0.024)):
            d.ellipse(((x - r) * W, (1 - y - r * 0.6) * H, (x + r) * W, (1 - y + r * 0.6) * H), fill=255)
    c = c * (1 - 0.60 * ink(w, h, marks))
    e = step(0.71, 0.75, far + 0.03 * (fbm(q * (8, 14, 1), 1.0, 2) - 0.5))[..., None]
    c = c * (1 - e) + L("#D3CCBE") * (0.85 + 0.3 * fbm(q * (20, 5, 1), 1.0, 3))[..., None] * e
    for x, y in rivets:
        r = np.hypot((u - x) * w, (v - y) * h) / (w / 144)
        c = np.where((r < 4.5)[..., None], L("#9A8E7C") * (0.7 + 0.1 * (4.5 - r))[..., None], c * (1 - 0.55 * step(7.5, 4.5, r))[..., None])
    return c


def flag(w, h):
    """The banner: moss cloth, three great strokes, dirt below, a rope hem above."""
    u, v, q = grid(w, h)
    n = fbm(q * (3, 3, 1), 1.0, 5, 4)
    c = (L(MOSS) * (0.55 + 0.75 * n)[..., None])
    c = c * (0.86 + 0.14 * np.sin(u * 2 * math.pi * 40) * np.sin(v * 2 * math.pi * 40))[..., None]
    c = c * (0.80 + 0.28 * np.sin(u * 5 * math.pi * 2 + 0.6))[..., None]
    k = step(0.40, 0.0, v + 0.30 * (fbm(q * (6, 6, 1), 1.0, 8) - 0.5))[..., None]
    c = c * (1 - k) + L("#3A2C1A") * k * 0.9
    k = ink(w, h, FLAG_SIGN)
    k = k * (0.97 - 0.55 * step(0.60, 0.74, fbm(q * (11, 11, 1), 1.0, 3)))[..., None]
    return c * (1 - k) + L(BONE) * (0.85 + 0.3 * n)[..., None] * k


def FLAG_SIGN(d, w, h):
    slashes(d, w, h, 255, 0.70, 0.30, 0.47, 0.76, 0.225, 0.155)


def disc(w, h):
    u, v, q = grid(w, h)
    c = L("#4A3626") * (0.6 + 0.8 * fbm(q * (6, 6, 1), 1.0, 5))[..., None]
    k = ink(w, h, lambda d, W, H: slashes(d, W, H, 255, 0.60, 0.16, 0.40, 0.84, 0.24, 0.15))
    k = k * (0.95 - 0.5 * step(0.60, 0.74, fbm(q * (9, 9, 1), 1.0, 3)))[..., None]
    return c * (1 - k) + L(BONE) * k


def rope(w, h):
    u, v, q = grid(w, h)
    return L("#B59660") * (0.30 + 0.85 * np.abs(np.sin((v * h / 9 + u * 2) * math.pi)))[..., None] * (0.8 + 0.4 * noise(q * (20, 20, 1), 1.0, 1))[..., None]


def rag(w, h):
    u, v, q = grid(w, h)
    return L(MOSS) * (0.35 + 0.8 * v * (0.6 + 0.8 * fbm(q * (12, 3, 1), 1.0, 2)))[..., None]


TILES = {"czaszka": (192, 160, bone_skin), "rog": (48, 128, horn), "blacha": (192, 96, rust), "topor": (144, 208, blade), "sztandar": (208, 224, flag), "tarcza": (80, 80, disc),
         "drewno": (40, 144, swatch("#7A5636", 0.35, 1.5, 4, 3, (9, 2))), "zelazo": (64, 64, swatch("#64503A", 0.45, 1.6, 6, 2)), "lina": (24, 128, rope), "strzep": (32, 48, rag)}

OUTFIT = ("outfit_warrior_meadows", {
    "look": "nag_wodz_wojownik", "name": "Zdobywca Topora", "base": "pogromca", "off": ["L7_Kapelusz", "L5_Peleryna"], "paint": paint, "ornament": ornament, "source_hair": "low",
    "gloss": {"czaszka": (0.0, 0.6), "rog": (0.0, 0.5), "blacha": (0.35, 0.6), "topor": (0.2, 0.55), "zelazo": (0.4, 0.55), "tarcza": (0.0, 0.7), "drewno": (0.0, 0.85), "lina": (0.0, 0.95),
              "sztandar": (0.0, 0.95), "strzep": (0.0, 0.95)}})
