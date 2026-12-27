"""Wyrmguard: the Warrior's trophy from Vaelgrath, the frost dragon (docs/zespol/postac/BRIEF-STROJE-BOSSOW.md).

The dusk knight's plate without the half-cape, the lantern and its chain: black steel under rime, the tabard turned into dragon
hide with the pale plates of the belly down the front. The ornament: the dragon's head with open jaws on the left shoulder, big
scales under it, and a spine of ice blades from the nape to below the belt.
NAG_SMOK=b draws the other direction that was tried: the head looks forward over the shoulder, the blades of the spine stand back."""

import math
import os

import numpy as np
from PIL import Image, ImageDraw

import barwniki as D
from nagrody import Ornament, cells, fbm, grid, noise, step

L = D.hex_lin
STEEL, STEEL_L, RIM, HIDE, BELLY = "#343D49", "#5A6775", "#9DB1C1", "#8B98A4", "#CBD3D6"
ICE_D, ICE, ICE_L, RIME, DARK, EYE = "#2F6FA6", "#86BEE4", "#E6F5FD", "#DCE8EF", "#10151C", "#6FE4FF"
LEAN = 12  # degrees
# squares of the atlas: the faces of the shoulder plates and of the collar inside their rims (the source's waves run along them),
# the inside of the right shoulder's plates, the cop with the lone buckle behind the elbow
FACES = (((510, 100), (850, 100), (850, 123), (510, 123)), ((590, 142), (711, 142), (783, 187), (518, 187)), ((32, 678), (278, 678), (298, 705), (12, 705)),
         ((14, 726), (282, 726), (286, 751), (12, 751)), ((636, 231), (752, 231), (786, 250), (799, 268), (799, 288), (588, 288), (588, 268), (600, 250)),
         ((598, 449), (712, 449), (727, 474), (584, 474)))
INSIDE = ((904, 828, 992, 852), (136, 1002, 232, 1020), (930, 474, 1022, 490))
COP = (930, 442, 1022, 468)


def scales(a, b, wide, high):
    """Overlapping scales, the tips down, on the plane (a, b up): (light 0..1.3 on each, the dark line under its edge 0..1, its random)."""
    v = b / high
    n = np.floor(v)

    def row(k):
        u = a / wide + 0.5 * (k % 2)
        i = np.floor(u)
        r = np.sin(i * 127.1 + k * 311.7) * 43758.5
        return u - i - 0.5, r - np.floor(r)
    du, r1 = row(n + 1)
    t = np.clip((n + 1 - v) / 0.72, 0, 1)
    edge = 0.52 * (1 - t) ** 0.62 * (t < 1) - np.abs(du)
    top = edge > 0
    dv, r0 = row(n)
    ln = np.where(top, n + 2 - v, n + 1 - v) / 1.72
    side = np.abs(np.where(top, du, dv))
    lit = 0.50 + 0.62 * np.clip(ln, 0, 1) - 0.45 * side
    lit = lit + 0.30 * step(0.10, 0.02, edge) * top + 0.16 * step(0.05, 0.0, side)
    return lit, step(0.10, 0.0, -edge) * ~top, np.where(top, r1, r0)


def plates(p):
    """The faces of the shoulder plates and of the collar in two rows of steel scales with frosted tips, no relief of the source."""
    im = Image.new("L", (1024, 1024))
    for q in FACES:
        ImageDraw.Draw(im).polygon(q, fill=255)
    on = np.asarray(im) / 255.0
    y, x = np.mgrid[0:1024, 0:1024].astype(float)
    foot = np.zeros((1024, 1024))
    for q in FACES:
        (x0, y0), (x1, y1) = np.min(q, 0), np.max(q, 0)
        foot[y0:y1 + 1, x0:x1 + 1] = y1
    lit, line, r = scales(x, foot - y + 2, 20.0, 12.5)
    tip = np.clip(lit - 0.95, 0, 0.35) / 0.35
    c = L(STEEL) * (0.55 + 0.75 * lit * (0.65 + 0.7 * r))[..., None]
    c = c * (1 - 0.35 * tip[..., None]) + L(RIM) * (0.35 * tip)[..., None]
    p.lay(c * (1 - 0.75 * line)[..., None], on)
    p.even = np.maximum(p.even, on)
    return on


def rime(p, mask, amount=1.0, seed=0):
    """Hoarfrost over the paint where `mask`: a torn edge, sparkling grain."""
    n = fbm(p.P, 5, seed, 4)
    k = step(0.42, 0.62, mask * 0.75 + 0.45 * (n - 0.5) + 0.05)
    p.lay(L(RIME) * (0.62 + 0.55 * fbm(p.P, 20, seed + 3))[..., None], k * amount)


def paint(p):
    tab, steel, arms, boots = ["L2_Tabard"], ["L3_Plyty"], ["L3_Rece"], ["L6_Buty"]
    # the gold scrolls engraved on the plates
    scrolls = [(430, 239, 474, 278), (886, 239, 934, 279), (882, 317, 930, 361), (636, 520, 676, 584), (100, 939, 150, 983), (606, 144, 698, 180), (650, 245, 744, 277)]
    p.mend(scrolls)
    p.heal(tab, (-0.36, 0.36, 0.55, 1.45), "front")  # the order's lantern
    p.swap(tab, [("#1E2A44 #141C30 #2A3A5C #24324A", "*" + HIDE), ("#C9A24E #E8C978 #7A5C2C", RIM)], g=0.7)
    p.swap([*steel, *arms, *boots], [("#8C9298 #5E656D #9AA0A6 #C4C9CF #3C4249", STEEL), ("#C9A24E #E8C978 #7A5C2C #B08A4A", RIM), ("#1E2A44 #2F4652", "#22405E")], g=1.15)
    p.swap(["L1_Kolczuga"], [("#98A0A8 #8A9199 #3A3F46 #5E656D", "#2A313B"), ("#C9A24E #E8C978 #7A5C2C", "#7F93A4")], g=1.1)
    p.swap(["L4_Pas"], [("#4A3326 #2E2019", "#232A35"), ("#C9A24E #E8C978 #7A5C2C #B08A4A", "#A9BCCB"), ("#1E2A44 #2F4652", "#3C82B8")], g=1.1)

    for x0, y0, x1, y1 in scrolls:
        p.c[y0:y1, x0:x1] = L(STEEL) * (0.72 + 0.5 * fbm(p.P, 9, 14))[y0:y1, x0:x1, None]
    y, x = np.mgrid[0:1024, 0:1024]  # the lantern on the buckle: a stone of ice
    k = np.hypot(x - 525, y - 994)
    p.lay(L(ICE_D) * 0.5 + (L(ICE_L) - L(ICE_D) * 0.5) * (step(15, 2, np.hypot(x - 521, y - 989)) * 0.9)[..., None], step(14, 12, k) * p.pl.of("L4_Pas"))
    p.even = np.maximum(p.even, k < 14)
    seam = p.pl.of(*tab) * step(0.10, 0.08, np.abs(p.x)) * (p.N[..., 1] > 0.05)
    p.lay(L(HIDE), seam, cloth=True)
    p.m = np.maximum(p.m, seam)

    # the tabard: dragon hide in big scales; the scales stay the dyed cloth. The mail under its back tail and on the back of the
    # thighs has them too: in a run it comes through the tail, and dark mail looked like a slit in it
    mail = p.pl.of("L1_Kolczuga") * step(0.42, 0.30, p.z)
    tail = mail * (p.y > 0.33) * (p.N[..., 1] > 0) * step(0.08, 0.0, np.abs(p.x) - 0.32 - 0.26 * step(-0.42, -0.22, p.z))
    thigh = mail * (p.y < 0.33) * (p.N[..., 1] > 0) * step(0.06, 0.20, p.y) * step(-0.25, -0.35, p.z) * step(-1.02, -0.85, p.z) * step(0.50, 0.38, np.abs(p.x))
    under = np.maximum(tail, thigh)
    p.lay(L(HIDE), under, cloth=True)
    p.m = np.maximum(p.m, under)
    p.even = np.maximum(p.even, under > 0.5)
    on = np.maximum(p.pl.of(*tab), under)
    round_ = np.arctan2(p.x, np.where(p.y < 0, -p.y, p.y) + 0.35) * 0.95
    lit, line, r = scales(round_, p.z + 0.015 * noise(p.P, 6, 1), 0.235, 0.20)
    crack = step(0.05, 0.015, cells(p.P, 7, 2)[1]) * step(0.45, 0.6, fbm(p.P, 3, 6))
    p.flat(tab, (-2, 2, -2, 3))
    p.flat(tab, (-2, 2, -2, 3), "front")
    p.c = np.where((on * p.m > 0.5)[..., None], L(HIDE), p.c)
    p.shade(lit * (0.72 + 0.50 * r) * (0.80 + 0.40 * fbm(p.P, 11, 4)), on * p.m)
    p.shade(0.30, on * p.m * line)
    p.shade(0.55, on * p.m * crack)
    p.shade(0.62, on * p.m * step(0.35, 0.75, np.abs(p.x)) * step(0.45, 0.65, p.z))
    p.shade(0.62, on * p.m * (p.y > 0.2) * (p.N[..., 1] < 0))  # the inside of the tail
    p.shade(0.45, thigh)
    # the belly: broad pale plates down the front, narrower towards the hem
    front = p.pl.of(*tab) * (p.y < 0.2) * step(0.05, 0.30, -p.N[..., 1])
    half = 0.40 - 0.10 * np.clip((0.9 - p.z) / 1.6, 0, 1)
    side = np.abs(p.x) / half
    k = (p.z + 0.10 * side**2) / 0.235
    f = k % 1
    plate = L(BELLY) * ((0.50 + 0.62 * (1 - f)) * (1 - 0.35 * side**2) * (0.80 + 0.45 * fbm(p.P * (1, 1, 2.2), 7, 8, 4)) * (0.88 + 0.24 * noise(np.stack([k * 0 + np.floor(k)] * 3, -1), 1.7, 3)))[..., None]
    plate = plate * (1 - 0.80 * step(0.13, 0.03, 1 - f))[..., None]
    plate = plate + L(ICE_L) * (0.35 * step(0.10, 0.02, f) * step(1.0, 0.6, side))[..., None]
    mask = front * step(1.0, 0.95, side + 0.06 * np.abs(((p.z / 0.235) % 1) - 0.5) * 2)
    p.shade(0.35, front * step(1.22, 1.02, side))
    p.lay(plate, mask)
    # the hem deep in ice
    rime(p, np.maximum(p.pl.of(*tab), tail) * step(-0.55, -1.02, p.z), 0.95, 2)

    # the plate: black steel, its big faces cut into scales, rime where snow would lie
    dome = p.pl.of(*steel)
    base = D.lum(p.c)
    big = dome * step(0.70, 0.95, np.abs(p.x)) * (base < 0.12) * (1 - plates(p))
    lit, line, r = scales(np.arctan2(p.y, np.abs(p.x) - 0.78) * 0.50, p.z, 0.20, 0.17)
    p.shade(0.55 + 0.95 * lit * (0.7 + 0.6 * r), big)
    p.shade(0.35, big * line)
    for names, seed in ((steel, 5), (arms, 6), (boots, 7)):
        p.shade(0.60 + 0.80 * fbm(p.P, 6, seed, 4), p.pl.of(*names))
    rime(p, dome * step(0.45, 0.95, p.N[..., 2]) * step(0.9, 1.4, p.z), 0.75, 9)
    rime(p, p.pl.of(*boots) * step(-1.80, -2.30, p.z), 0.75, 11)
    rime(p, p.pl.of(*arms) * step(0.22, 0.02, p.z) * (p.z > -0.12), 0.8, 12)
    # the inside of the right shoulder's plates: worn steel under rime, not a black hole; the cop behind the elbow: plain mail
    for x0, y0, x1, y1 in INSIDE:
        n = fbm(p.P, 7, 21, 4)[y0:y1, x0:x1, None]
        k = step(0.42, 0.62, n)
        p.c[y0:y1, x0:x1] = L(STEEL_L) * (0.55 + 0.7 * n) * (1 - k) + L(RIME) * 0.75 * k
        p.even[y0:y1, x0:x1] = 1
    # veins of ice in the greaves and the vambraces
    d, e, _ = cells(p.P, 3.4, 5)
    vein = step(0.055, 0.012, e) * step(0.40, 0.58, fbm(p.P, 2.6, 9))
    p.lay(L(ICE) * 1.05, p.pl.of(*arms, *boots) * vein * (p.metal > 0.3) * 0.9)
    x0, y0, x1, y1 = COP
    near = p.pl.of("L1_Kolczuga") * (np.abs(p.x) > 0.7) * (p.z > 0.65) * (p.z < 1.0) > 0
    p.c[y0:y1, x0:x1] = p.c[near].mean(0) * (0.8 + 0.4 * fbm(p.P, 16, 22))[y0:y1, x0:x1, None]
    p.m[y0:y1, x0:x1] = 0
    p.even[y0:y1, x0:x1] = 1


# ---------------------------------------------------------------------------------------------------------------
# the ornament


def unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def curve(a, b, c, d, n):
    """n + 1 points of a Bezier curve."""
    a, b, c, d = (np.array(q, float) for q in (a, b, c, d))
    return [a * (1 - t) ** 3 + 3 * b * t * (1 - t) ** 2 + 3 * c * t * t * (1 - t) + d * t**3 for t in np.linspace(0, 1, n + 1)]


def facing(o, pts, tile, uvs, inside):
    """A face turned away from the point `inside`."""
    pts = [np.array(q, float) for q in pts]
    n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
    if n @ (sum(pts) / len(pts) - np.array(inside, float)) < 0:
        pts, uvs = pts[::-1], uvs[::-1]
    o.face(pts, tile, uvs)


def blade(o, a, b, across, wide, thick, waist=0.34, tile="lod", kink=0.0):
    """A blade of ice from `a` to its point `b`: a diamond in section, widest at `waist`."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    x = np.array(across, float)
    x = unit(x - d * (x @ d) / (d @ d))
    y = np.cross(unit(d), x)
    rings = [[a + d * t + (x * math.cos(q) * wide + y * math.sin(q) * thick) * k + x * kink * t for q in np.arange(4) * math.pi / 2] for t, k in ((0, 0.72), (waist, 1.0))]
    for j in range(4):
        i = (j + 1) % 4
        facing(o, [rings[0][j], rings[0][i], rings[1][i], rings[1][j]], tile, [(j / 4, 0), ((j + 1) / 4, 0), ((j + 1) / 4, waist), (j / 4, waist)], a + d * waist / 2)
        facing(o, [rings[1][j], rings[1][i], b], tile, [(j / 4, waist), ((j + 1) / 4, waist), ((j + 0.5) / 4, 1)], a + d * waist)


def scale(o, root, tip, across, wide, lift, tile="luska"):
    """One big scale: a keeled kite from `root` to `tip`, the keel raised by `lift`; its back seen too."""
    root, tip, x = (np.array(q, float) for q in (root, tip, across))
    m = root + (tip - root) * 0.42
    lift = np.array(lift, float)
    l, r, k = m + x * wide, m - x * wide, m + lift
    want = m - lift * 3
    for f, uv in (([root, l, k], [(0.5, 1), (0, 0.58), (0.5, 0.58)]), ([l, tip, k], [(0, 0.58), (0.5, 0), (0.5, 0.58)]),
                  ([root, k, r], [(0.5, 1), (0.5, 0.58), (1, 0.58)]), ([r, k, tip], [(1, 0.58), (0.5, 0.58), (0.5, 0)])):
        facing(o, f, tile, uv, want)
    facing(o, [root, l, tip, r], tile, [(0.5, 1), (0, 0.58), (0.5, 0), (1, 0.58)], m + lift * 3)


def loft(o, frame, prof, tile, v0=0.0, v1=1.0):
    """A skin over the sections (t, half width, top, bottom) along the frame's first axis; u round it from the crown."""
    a, d, s, up = frame
    rings = []
    for t, w, hi, lo in prof:
        mid = lo + (hi - lo) * 0.42
        half = [(0, hi), (0.58 * w, hi * 0.92 + mid * 0.08), (w, mid), (0.80 * w, lo + (hi - lo) * 0.06), (0, lo)]
        pts = half + [(-x, z) for x, z in half[3:0:-1]]
        rings.append([a + d * t + s * x + up * z for x, z in pts])
    span = prof[-1][0] - prof[0][0]
    v = [v0 + (v1 - v0) * (q[0] - prof[0][0]) / span for q in prof]
    for i in range(len(rings) - 1):
        c = (sum(rings[i]) + sum(rings[i + 1])) / 16
        for k in range(8):
            j = (k + 1) % 8
            facing(o, [rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]], tile, [(k / 8, v[i]), ((k + 1) / 8, v[i]), ((k + 1) / 8, v[i + 1]), (k / 8, v[i + 1])], c)
    mid = sum(sum(r) for r in rings) / (8 * len(rings))
    for r, w in ((rings[0], v[0]), (rings[-1], v[-1])):
        facing(o, r, tile, [(0.10 * math.cos(k * math.pi / 4) % 1, w + (0.07 + 0.06 * math.sin(k * math.pi / 4)) * (1 if w < 0.5 else -1)) for k in range(8)], mid)


def turned(d, up, deg):
    """The axes d, up nodded down by `deg`."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return d * c - up * s, up * c + d * s


def head(o, at, d, big=1.0):
    """The dragon's head: `at` the back of its skull, `d` where it looks."""
    d = unit(d)
    s = unit(np.cross((0, 0, 1.0), d))
    up = np.cross(d, s)
    at = np.array(at, float)
    d, s, up = d * big, s * big, up * big
    q = lambda t, x, z: at + d * t + s * x + up * z  # noqa: E731
    loft(o, (at, d, s, up), ((-0.19, 0.10, 0.09, -0.12), (-0.09, 0.22, 0.22, -0.21), (0.10, 0.31, 0.31, -0.24), (0.30, 0.33, 0.30, -0.13), (0.46, 0.23, 0.19, -0.05), (0.72, 0.17, 0.13, -0.04), (0.90, 0.175, 0.17, -0.05), (1.02, 0.10, 0.07, -0.05)), "leb")
    # the lower jaw, wide open
    jd, ju = turned(d, up, 27)
    j0 = q(0.12, 0, -0.17)
    loft(o, (j0, jd, s, ju), ((0, 0.24, 0.05, -0.12), (0.34, 0.17, 0.02, -0.11), (0.66, 0.13, 0.02, -0.09), (0.80, 0.06, 0.03, -0.03)), "szczeka")
    jaw = lambda t, x, z: j0 + jd * t + s * x + ju * z  # noqa: E731
    for g in (1, -1):
        for t, x, ln, w in ((0.94, 0.12, 0.21, 0.045), (0.78, 0.15, 0.13, 0.036), (0.64, 0.165, 0.17, 0.040), (0.50, 0.19, 0.11, 0.034)):
            o.tube([q(t, x * g, -0.02), q(t - 0.02, x * g * 1.02, -0.05 - ln)], [w, 0], 4, "kiel", caps=False)
        for t, x, ln, w in ((0.70, 0.09, 0.19, 0.040), (0.55, 0.12, 0.10, 0.032), (0.40, 0.14, 0.14, 0.036)):
            o.tube([jaw(t, x * g, 0.0), jaw(t - 0.02, x * g, 0.03 + ln)], [w, 0], 4, "kiel", caps=False)
        # the brow: a heavy wedge over the eye
        o.tube([q(0.12, 0.27 * g, 0.20), q(0.30, 0.30 * g, 0.26), q(0.52, 0.17 * g, 0.18)], [0.05, 0.075, 0.02], 5, "rog", v0=0.3, v1=0.5)
        # the great horn: up and out, then back
        b = q(0.10, 0.20 * g, 0.22)
        path = curve(b, b + d * 0.10 + s * 0.24 * g + up * 0.26, b + d * 0.12 + s * 0.46 * g + up * 0.62, b - d * 0.26 + s * 0.50 * g + up * 1.02, 5)
        # both lean away from the wearer's hair (the inner one alone would hide the outer one from the back)
        c, k = math.cos(math.radians(LEAN)), math.sin(math.radians(LEAN))
        path = [b + ((v[0] - b[0]) * c + (v[2] - b[2]) * k, v[1] - b[1], (v[2] - b[2]) * c - (v[0] - b[0]) * k) for v in path]
        o.tube(path, [0.125 * big, 0.118 * big, 0.098 * big, 0.075 * big, 0.045 * big, 0], 6, "rog", caps=False)
        # the mane of ice behind the cheeks and under the jaw
        for t, x, z, to, w in ((0.04, 0.27, -0.02, (-0.12, 0.40, 0.05), 0.075), (0.08, 0.28, -0.14, (-0.02, 0.32, -0.26), 0.070), (0.12, 0.25, 0.14, (-0.10, 0.36, 0.26), 0.07)):
            a = q(t, x * g, z)
            blade(o, a, a + d * to[0] + s * to[1] * g + up * to[2], up if abs(to[2]) < 0.1 else d, w, 0.03)
        a = jaw(0.55, 0.06 * g, -0.08)
        blade(o, a, a - ju * 0.30 - d * 0.02 + s * 0.04 * g, d, 0.06, 0.028)
    # the crest on the crown
    for t, z, ln, w in ((0.02, 0.26, 0.34, 0.075), (0.20, 0.29, 0.30, 0.065), (0.38, 0.24, 0.20, 0.050)):
        a = q(t, 0, z - 0.04)
        blade(o, a, a + up * ln - d * ln * 0.45, d, w, 0.032)
    a = jaw(0.74, 0, -0.06)
    blade(o, a, a - ju * 0.34 - d * 0.03, d, 0.06, 0.03)


def shoulder(o):
    """The left shoulder in three rows of big scales over a dark dome."""
    c, r = np.array([0.90, 0.0, 1.28]), np.array([0.50, 0.55, 0.56])
    on = lambda az, el, k=1.0: c + r * k * (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))  # noqa: E731
    n = 10
    rings = [[on(2 * math.pi * k / n, math.radians(e), 0.96) for k in range(n)] for e in (-4, 38, 70)]
    for i in range(2):
        for k in range(n):
            if k == 5 or (k == 4 and i == 0):
                continue
            j = (k + 1) % n
            facing(o, [rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]], "spod", [(0, 0), (1, 0), (1, 1), (0, 1)], c)
    facing(o, rings[2], "spod", [(0.5, 0.5)] * n, c)
    for row, (hi, lo, count, k) in enumerate(((78, 34, 7, 1.10), (50, 6, 9, 1.08), (24, -22, 10, 1.06))):
        for i in range(count):
            az = math.radians(-150 + 300 * (i + 0.5) / count)
            side = np.array([-math.sin(az), math.cos(az), 0])
            a, b = on(az, math.radians(hi), 1.0), on(az, math.radians(lo), k + 0.03)
            m = (a + b) / 2 - c
            scale(o, a, b, side, 0.245 - 0.015 * row, unit(m) * 0.075)


def gorget(o):
    """Three big scales from the collar over the right shoulder: they close the gap between the two."""
    for g in (1, -1):
        scale(o, (-0.47, 0.15 * g, 1.835), (-1.04, 0.38 * g, 1.755), (0.10, 1 * g, -0.42), 0.21, (0, 0.03 * g, 0.075))
    scale(o, (-0.45, 0, 1.885), (-1.12, 0, 1.875), (0, 1, 0), 0.21, (0, 0, 0.07))


def spine(o, worn, stand=False):
    """Kite plates down the back, three blades of ice on each: a long heavy one that stands off the back, two short ones to the sides."""
    zs = (1.50, 1.16, 0.80, 0.42, 0.04)
    long = (0.52, 0.66, 0.70, 0.62, 0.56)
    #        length, degrees up, width, of the left and the right blade
    pairs = (((0.66, 34, 0.105), (0.56, 40, 0.095)), ((0.74, 8, 0.120), (0.68, 14, 0.120)), ((0.72, -16, 0.115), (0.60, -12, 0.105)),
             ((0.48, -36, 0.095), (0.56, -34, 0.100)), ((0.40, -58, 0.080), (0.34, -56, 0.075)))
    ys = []
    for z in zs:
        y = max(float(w[1]) for w in (worn.back(x, z + h) for x in (-0.12, 0, 0.12) for h in (-0.18, 0, 0.18)) if w is not None)
        ys.append(y)
    ys = [max(ys[max(i - 1, 0):i + 2]) for i in range(len(ys))]
    for i, (z, y, ln, pair) in enumerate(zip(zs, ys, long, pairs)):
        w = 0.25 - 0.016 * i
        scale(o, (0, y + 0.02, z + 0.27), (0, y + 0.13, z - 0.32), (1, 0, 0), w, (0, 0.11, 0))
        a = np.array([0, y + 0.08, z])
        if stand:
            blade(o, a, a + (0, ln * 1.25, ln * 0.25), (0, 0, 1), 0.12, 0.05)
        else:
            blade(o, a + (0, 0, 0.03), a + (0.03 * (-1) ** i, ln * 0.92, -ln * 0.62), (1, 0, 0), 0.165, 0.100)
        for g, (n, deg, wide) in zip((1, -1), pair):
            t, n = math.radians(deg), n * 0.65
            b = a + (0.10 * g, -0.03, 0.02)
            blade(o, b, b + (n * math.cos(t) * g, 0.20, n * math.sin(t)), (0, 0, 1), wide, 0.052)


def ornament(worn):
    o = Ornament()
    o.sharp = 32
    other = os.environ.get("NAG_SMOK") == "b"
    shoulder(o)
    gorget(o)
    if other:
        head(o, (0.96, 0.10, 2.08), (0.16, -1, -0.12), 0.95)
    else:
        head(o, (0.98, 0.02, 2.08), (1, 0.30, -0.10), 0.94)
    spine(o, worn, other)
    # the great scale on the breast
    f = min(float(worn.front(x, z)[1]) for x in (-0.12, 0, 0.12) for z in (1.0, 1.2, 1.4))
    for z, w in ((1.05, 0.17), (1.27, 0.24)):
        scale(o, (0, f - 0.02, z + 0.26), (0, f - 0.07, z - 0.26), (1, 0, 0), w, (0, -0.085, 0))
    return o, TILES


# ---------------------------------------------------------------------------------------------------------------
# the swatches


def hide(w, h, base="#AEB8BE", wide=0.125, high=0.075):
    """Cracked pale hide in small scales, their tips towards v = 0."""
    u, v, q = grid(w, h)
    lit, line, r = scales(u, v, wide, high)
    c = L(base) * (lit * (0.75 + 0.45 * r) * (0.80 + 0.45 * fbm(q * (9, 9, 1), 1.0, 3, 4)))[..., None]
    c = c * (1 - 0.65 * line)[..., None]
    return u, v, q, c


def face(w, h):
    """The head: u round it (0 the crown, 0.25 the sides, 0.5 below), v from the nape to the nose."""
    u, v, q, c = hide(w, h, "#C6D0D6")
    side = np.minimum(u, 1 - u)
    c = c * (1.25 - 0.85 * step(0.24, 0.44, side))[..., None]
    c = c * (1 - 0.45 * step(0.10, 0.0, v))[..., None]
    # the eye, slanted to the nose, in a dark socket
    x, y = (side - 0.195 - 0.25 * (v - 0.42)) / 0.050, (v - 0.42) / 0.080
    r = np.hypot(x, y)
    k = step(1.75, 1.25, r)[..., None]
    c = c * (1 - k) + L(DARK) * k
    k = step(1.05, 0.85, np.hypot(x * 1.35, y))[..., None]
    c = c * (1 - k) + (L(EYE) * (1.15 - 0.45 * np.abs(x))[..., None]) * k
    k = (step(0.24, 0.12, np.abs(y)) * step(0.95, 0.8, np.abs(x)))[..., None]
    c = c * (1 - k) + L("#07202E") * k
    # the nostril, the lip over the teeth
    k = step(1.1, 0.7, np.hypot((side - 0.15) / 0.045, (v - 0.915) / 0.040))[..., None]
    c = c * (1 - k) + L(DARK) * k
    k = (step(0.33, 0.35, side) * step(0.36, 0.42, v))[..., None]
    c = c * (1 - k) + L("#4B2F3A") * 0.55 * k
    return c


def jaw(w, h):
    """The lower jaw: its inside (u = 0) dark, the rest hide."""
    u, v, q, c = hide(w, h, "#9AA6AE")
    side = np.minimum(u, 1 - u)
    k = step(0.17, 0.14, side)[..., None]
    tongue = step(0.09, 0.07, side) * step(0.86, 0.78, v)
    return c * (1 - k) + (L("#3A2630") * (1 - tongue[..., None]) + L("#7C5566") * tongue[..., None]) * k


def ice(w, h):
    """A blade: four facets, each its own light, deep blue at the root and white at the edges and the tip."""
    u, v, q = grid(w, h)
    k = np.floor(u * 4).astype(int) % 4
    t = np.clip(v + 0.20 * (fbm(q * (5, 7, 1), 1.0, 4) - 0.5), 0, 1)
    a, b = step(0.0, 0.42, t)[..., None], step(0.34, 0.95, t)[..., None]
    c = (L(ICE_D) * (1 - a) + L(ICE) * a) * (1 - b) + L(ICE_L) * b
    c = c * np.array([1.18, 0.74, 0.92, 1.30])[k][..., None]
    e = np.abs(((u * 4) % 1) - 0.5) * 2
    c = c + L(ICE_L) * (0.55 * step(0.84, 0.98, e))[..., None]
    crack = step(0.055, 0.015, cells(q * (5, 9, 1), 1.0, 3)[1])
    return c + L(ICE_L) * (0.30 * crack)[..., None]


def plate(w, h):
    """A big scale: v from its tip (0) to its root, a pale worn rim, growth lines, cracks, a touch of ice at the tip."""
    u, v, q = grid(w, h)
    x = np.abs(u - 0.5) * 2
    wide = np.where(v < 0.58, v / 0.58, (1 - v) / 0.42)
    rim = wide - x
    n = fbm(q * (7, 9, 1), 1.0, 2, 4)
    c = L("#97A3AC") * (0.42 + 0.55 * step(0.95, 0.15, v) + 0.35 * n)[..., None]
    c = c * (1 - 0.09 * step(0.2, 0.9, np.sin((v + 0.12 * x * x) * 40 + 3 * n)))[..., None]
    c = c * (1 - 0.5 * step(0.05, 0.015, cells(q * (5, 6, 1), 1.0, 7)[1]) * step(0.4, 0.55, n))[..., None]
    k = (step(0.17, 0.08, rim) * step(0.70, 0.55, v))[..., None]
    c = c * (1 - k) + L(RIME) * (0.75 + 0.5 * n)[..., None] * k
    k = step(0.26, 0.05, v)[..., None] * 0.75
    return c * (1 - k) + L(ICE) * k


def horn(w, h):
    u, v, q = grid(w, h)
    n = fbm(q * (12, 5, 1), 1.0, 4, 4)
    t = step(0.10, 0.90, v)[..., None]
    c = (L("#56616D") * (1 - t) + L("#CAD6DE") * t) * (0.55 + 0.85 * n)[..., None]
    c = c * (1 - 0.45 * step(0.55, 1.0, np.sin(v * 85 + 3 * n)) * step(0.85, 0.6, v))[..., None]
    k = step(0.80, 0.96, v)[..., None]
    return c * (1 - k) + L(ICE_L) * k


def tooth(w, h):
    u, v, q = grid(w, h)
    return (L("#8E8B84") * (1 - v[..., None]) + L("#F2F1EA") * v[..., None]) * (0.85 + 0.25 * noise(q * (6, 6, 1), 1.0, 1))[..., None]


def under(w, h):
    u, v, q = grid(w, h)
    return L("#3F4C5A") * (0.6 + 0.8 * fbm(q * (6, 6, 1), 1.0, 1))[..., None]


TILES = {"leb": (256, 224, face), "szczeka": (128, 96, jaw), "lod": (128, 128, ice), "luska": (96, 128, plate), "rog": (64, 160, horn), "kiel": (24, 40, tooth), "spod": (32, 32, under)}

OUTFIT = ("outfit_warrior_frostpeak", {
    "look": "nag_smok_wojownik", "name": "Smocza Straż", "base": "rycerz_zmierzchu", "off": ["L5_Latarnia", "L5_Peleryna", "L5_Ozdoby"], "paint": paint, "ornament": ornament,
    "extract": {"L5_Latarnia": {"from": "L5_Ozdoby", "bones": ["Cape1"]}},
    "gloss": {"leb": (0.0, 0.62), "szczeka": (0.0, 0.62), "lod": (0.0, 0.16), "luska": (0.05, 0.5), "rog": (0.0, 0.55), "kiel": (0.0, 0.35), "spod": (0.3, 0.6)}})
