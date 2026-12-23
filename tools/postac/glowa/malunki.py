"""Face paints for head B: one image each, white and see-through, laid out like the face's texture (planar front,
rzezba.FACE_HALF). The game tints it with the paint colour and lays it as a Decal over the head, on every face alike.

    PAINTS[id]() -> 1024 RGBA, grey-white strokes with their alpha (the brush, worn edges)
    over(face_texture, id, colour) -> the face with its paint, for the previews
    python -I malunki.py [DIR]     writes DIR/<id>.png, ready to upload (default art/zespol/kreator/malunki)

A stroke knows its own frame (s along, v across), so the bristles, the dry end and the worn gaps run with the hand.
Whatever is drawn, `Coat.image` keeps the eyes, the lips and the nostrils of all eight faces clear, and
the ears' corner.
"""

import functools
import os
import sys

import numpy as np
from PIL import Image
from scipy.interpolate import CubicSpline
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import malarz
import rzezba as rz

ss = malarz.ss
SIDE = 0.415  # the texture stretches beyond this |x|
TOP = 0.88  # paint is never quite opaque


def noise(u, v, seed):
    """Smooth value noise, about 0..1, one feature per unit."""
    g = np.random.default_rng(seed).random((64, 64))
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    i0, i1, j0, j1 = i % 64, (i + 1) % 64, j % 64, (j + 1) % 64
    return (g[i0, j0] * (1 - a) + g[i1, j0] * a) * (1 - b) + (g[i0, j1] * (1 - a) + g[i1, j1] * a) * b


@functools.lru_cache(1)
def clear_zone():
    """Studs from the nearest eye opening, lip or nostril of any of the eight faces."""
    import twarze
    p = malarz.Paint()
    ax = np.abs(p.X)
    m = np.zeros_like(p.a, bool)
    for f, _ in twarze.FACES.values():
        s = rz.Sculpt(f)
        x, up, lo = s.lids(np.linspace(0, 1, 60))
        m |= (ax > x[0]) & (ax < x[-1]) & (p.Z < np.interp(ax, x, up) + 0.006) & (p.Z > np.interp(ax, x, lo))
        w = 0.105 + f.mouth_w
        env = np.sqrt(np.clip(1 - (ax / w) ** 2, 0, 1))
        m |= (ax < w) & (np.abs(p.Z - rz.MOUTH_Z + 0.004) < 0.004 + (0.040 + 1.1 * f.lips) * env)
        nz = rz.NOSE_Z - f.nose_len
        m |= ((ax - 0.026 - 0.5 * f.nose_w) / 0.022) ** 2 + ((p.Z - nz + 0.034) / 0.014) ** 2 < 1
    return distance_transform_edt(~m) * p.px


class Coat(malarz.Paint):
    """Paint on skin: `a` how much, `tone` how light."""

    def __init__(self):
        super().__init__()
        self.tone = np.full_like(self.a, 0.93)
        self.grain = 0.6 * noise(self.X * 210, self.Z * 210, 7) + 0.4 * noise(self.X * 95, self.Z * 95, 8)

    def put(self, sl, alpha, tone):
        a = self.a[sl]
        self.tone[sl] = np.where(alpha > 0.004, self.tone[sl] * (1 - alpha) + tone * alpha, self.tone[sl])
        self.a[sl] = a + (TOP - np.minimum(a, TOP)) * alpha

    def brush(self, pts, width, seed, load=1.0, dry=0.6, k=1.0, lanes=9.0, rough=0.10, ragged=0.16, tone=0.93,
              begin=0.0):
        """A stroke through `pts` (a smooth curve). width: studs, one or a list along it. load: how wet, dry: how much
        of it is gone at the end, lanes: bristles per half width, rough: the edge's wobble, ragged: the end's (a share
        of the length), begin: studs by which a dry start is ragged, 0 = the round dab of a wet one."""
        pts = np.asarray(pts, float)
        q = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
        t = np.linspace(0, q[-1], 420)
        c = CubicSpline(q, pts)(t) if len(pts) > 2 else pts[0] + (pts[1] - pts[0]) * (t / q[-1])[:, None]
        w = np.atleast_1d(np.asarray(width, float)) / 2
        w = np.interp(t / t[-1], np.linspace(0, 1, len(w)), w) if len(w) > 1 else np.full(len(t), w[0])
        pad = w.max() * 1.4 + 0.012
        lo, hi = c.min(0) - pad, c.max(0) + pad
        h = self.n * self.px / 2
        sl = (slice(max(int((h - hi[1]) / self.px), 0), max(int((h - lo[1]) / self.px), 0)),
              slice(max(int((h - hi[0]) / self.px), 0), max(int((h - lo[0]) / self.px), 0)))
        x, z = self.X[sl], self.Z[sl]
        _, i = cKDTree(c).query(np.stack([x.ravel(), z.ravel()], -1))
        i = i.reshape(x.shape)
        d = np.gradient(c, axis=0)
        d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]
        dx, dz = x - c[i, 0], z - c[i, 1]
        along = dx * d[i, 0] + dz * d[i, 1]  # past the ends only
        across = dz * d[i, 0] - dx * d[i, 1]
        hw = np.maximum(w[i], 0.0012)
        s, v = t[i] + along, across / hw
        u = s / t[-1]
        px = self.px / hw
        # the outline: a rounded wet start, a wobbling edge, an end that every bristle leaves at its own place
        back = np.clip(-s, 0, None) / hw
        end = 1 - ragged * noise(v * lanes * 0.45 + 40, 3.5, seed + 1) ** 1.3
        past = np.clip(u - end, 0, None) * t[-1]
        edge = np.hypot(v, back) * (1 + rough * 2 * (noise(s * 38, np.sign(v) * 5 + 20, seed + 2) - 0.5)
                                    + rough * (noise(s * 120, np.sign(v) * 5 + 20, seed + 3) - 0.5))
        body = (1 - ss(1 - 1.6 * px, 1 + 0.8 * px, edge)) * (1 - ss(0, 0.012, past))
        if begin:
            body = body * ss(0, 0.010, s - begin * noise(v * lanes * 0.45 + 7, 9.5, seed + 6))
        # the bristles: long streaks; the drier the brush the fewer of them leave paint, and the skin's grain shows
        hair = 0.62 * noise(v * lanes + 11, s * 5, seed + 4) + 0.38 * noise(v * lanes * 2.3, s * 11, seed + 5)
        wet = load - dry * ss(0.25, 1.0, u) - 0.16 * ss(0.55, 1.0, np.abs(v))
        cover = ss(-0.13, 0.13, 0.62 * hair + 0.38 * self.grain[sl] - (0.72 - 0.62 * wet))
        rim = ss(0.62, 0.92, np.abs(v)) * ss(0.5, 0.9, wet)  # wet paint gathers at the edge
        a = body * cover * k * (0.84 + 0.16 * hair)
        self.put(sl, np.clip(a, 0, 1), np.clip(tone - 0.13 + 0.17 * hair + 0.05 * rim, 0, 1))

    def both(self, pts, width, seed, **k):
        """The stroke on both sides, each by hand: not a mirror image."""
        for sd in (1, -1):
            r = np.random.default_rng(seed * 7 + sd)
            q = np.asarray(pts, float) * [sd, 1]
            self.brush(q + r.normal(0, 0.0022, 2), np.asarray(width, float) * r.uniform(0.94, 1.06), seed * 31 + 9 * sd,
                       **k)

    def dot(self, x, z, r, seed, k=1.0, tone=0.95):
        """A fingertip's dab; none where the eyes or the lips would cut it."""
        row, col = (int((0.5 - q / (2 * rz.FACE_HALF)) * self.n) for q in (z, x))
        if clear_zone()[row, col] < r + 0.02:
            return
        a = np.arctan2(self.Z - z, self.X - x)
        d = np.hypot(self.X - x, self.Z - z) / r
        d = d * (1 + 0.16 * (noise(a * 1.6 + 9, 2.5, seed) - 0.5) + 0.10 * (noise(a * 5 + 40, 8.5, seed) - 0.5))
        m = (1 - ss(1 - 2 * self.px / r, 1 + self.px / r, d)) * ss(0.10, 0.36, self.grain + 0.25 * ss(0.1, 0.8, d))
        self.put(np.s_[:, :], m * k, tone - 0.10 * (1 - ss(0.2, 0.95, d)))

    def dots(self, pts, r, seed, **k):
        for i, (x, z) in enumerate(pts):
            for sd in (1, -1):
                self.dot(sd * x, z, r[i] if np.ndim(r) else r, seed + 2 * i + (sd > 0), **k)

    def image(self, margin=0.017):
        d = clear_zone() + 0.007 * (noise(self.X * 45, self.Z * 45, 91) - 0.5)
        a = self.a * ss(margin - 0.004, margin + 0.005, d) * (1 - ss(SIDE - 0.018, SIDE, np.abs(self.X)))
        a = np.where((self.X > 0.37) & (self.Z < -0.37), 0, a)
        a = np.where(a < 0.008, 0, a)
        g = np.clip(self.tone, 0, 1)
        return Image.fromarray((np.dstack([g, g, g * 0.985, a]) * 255 + 0.5).clip(0, 255).astype(np.uint8), "RGBA")


def paint_freckles():
    """Sun on the skin: thick over the nose and the cheekbones, a few strays; darker than the paint, like skin."""
    c = Coat()
    r = np.random.default_rng(12)
    placed = []
    while len(placed) < 145:
        far = len(placed) > 132
        x = r.normal(0, 0.24 if far else 0.17)
        z = r.uniform(-0.34, 0.03) if far else -0.072 + r.normal(0, 0.038) - 0.55 * max(abs(x) - 0.13, 0) ** 2
        size = r.choice((0.0058, 0.0085, 0.0122), p=(0.42, 0.38, 0.20)) * r.uniform(0.85, 1.15)
        size *= 0.65 if far else 1
        if abs(x) > 0.36 or any(np.hypot(x - a, z - b) < 0.9 * (size + q) + 0.003 for a, b, q in placed):
            continue
        if (z > 0.01 or z < -0.20) and abs(x) < 0.12:  # a lone dot on the axis reads as a mark, not as sun
            continue
        placed.append((x, z, size))
        fade = 1 - 0.55 * ss(0.22, 0.36, abs(x))
        m = c.blob(x, z, size * r.uniform(1.0, 1.35), size * r.uniform(0.85, 1.05), 0.35)
        m = m * (0.8 + 0.4 * (c.grain - 0.5))
        c.put(np.s_[:, :], m * r.uniform(0.62, 1.0) * fade, r.uniform(0.44, 0.60))
    return c.image(0.010)


def paint_stripes():
    """War stripes: two broad parallel bands of a flat brush across each cheek, dry towards the jaw."""
    c = Coat()
    for i, (x, z, l) in enumerate(((0.118, -0.082, 0.262), (0.150, -0.176, 0.216))):
        a, b = (x, z), (x + l, z - 0.40 * l)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.010)
        c.both([a, mid, b], [0.060, 0.065, 0.065, 0.058], 20 + i, load=1.0, dry=0.62, lanes=10, ragged=0.28,
               begin=0.012)
    return c.image()


def paint_band():
    """One wide brush from temple to temple, the eyes left bare; below it the same brush once more, nearly dry."""
    c = Coat()
    c.brush([(-0.385, -0.052), (-0.2, -0.078), (0, -0.074), (0.2, -0.080), (0.392, -0.050)],
            [0.050, 0.074, 0.070, 0.076, 0.050], 47, load=0.62, dry=0.22, lanes=9, rough=0.16, ragged=0.16, begin=0.07)
    c.brush([(0.400, 0.058), (0.2, 0.040), (0, 0.028), (-0.2, 0.040), (-0.400, 0.058)],
            [0.165, 0.205, 0.200, 0.205, 0.165], 41, load=1.0, dry=0.42, lanes=17, rough=0.05, ragged=0.10, begin=0.04)
    c.brush([(-0.385, 0.030), (-0.2, 0.012), (0, 0.004), (0.2, 0.012), (0.370, 0.036)], [0.14, 0.19, 0.20, 0.19, 0.12],
            43, load=0.70, dry=0.40, lanes=19, rough=0.07, ragged=0.16, k=0.85, begin=0.07)
    return c.image()


def paint_cheeks():
    """A hunter's marks: three short, fat dabs of a thumb on each cheekbone, rising outwards."""
    c = Coat()
    for i, (x, w, l) in enumerate(((0.166, 0.060, 0.076), (0.256, 0.054, 0.068), (0.334, 0.042, 0.052))):
        z = -0.170 + 0.18 * (x - 0.17)
        c.both([(x + 0.55 * l, z + l), (x + 0.05 * l, z), (x - 0.62 * l, z - l)], [0.8 * w, w, 0.55 * w], 60 + i,
               load=1.08, dry=0.62, lanes=6, ragged=0.20, rough=0.08)
    return c.image()


def paint_ash():
    """Ash wiped by hand: four fingers drawn over one cheek to the jaw, three along the brow, two on the other side."""
    c = Coat()

    def drag(lines, width, seed, k, load=0.86, dry=0.62):
        """Fingers side by side: each its own streak with a clear edge, the palm's thin film between them."""
        film = Coat()
        for i, pts in enumerate(lines):
            o = Coat()
            o.brush(pts, np.asarray(width) * (1.04, 1.12, 1.04, 0.92)[i % 4], seed + i, load=load, dry=dry, lanes=5,
                    rough=0.09, ragged=0.34, begin=0.030)
            film.brush(pts, np.asarray(width) * 1.7, seed + 20 + i, load=0.50, dry=0.30, lanes=9, rough=0.12,
                       ragged=0.4, begin=0.05)
            a = 0.50 * c.blur(o.a, 0.008) + 0.55 * o.a
            c.put(np.s_[:, :], np.clip(a * k * (0.72 + 0.42 * noise(c.X * 26, c.Z * 26, seed + 60)), 0, 1),
                  0.76 + 0.20 * noise(c.X * 40, c.Z * 40, seed + 61))
        c.put(np.s_[:, :], 0.38 * c.blur(film.a, 0.006) * k, 0.80)

    x0, x2, z2 = (0.122, 0.098, 0.104, 0.134), (0.365, 0.372, 0.338, 0.268), (-0.200, -0.268, -0.326, -0.352)
    drag([[(x0[i], -0.075 - 0.052 * i), (0.215 + 0.002 * i, -0.112 - 0.055 * i), (x2[i], z2[i])] for i in range(4)],
         [0.030, 0.044, 0.042, 0.030], 71, 1.05)
    drag([[(a, 0.338 - 0.050 * i), (0.0, 0.372 - 0.050 * i), (b, 0.325 - 0.050 * i)]
          for i, (a, b) in enumerate(((-0.205, 0.190), (-0.240, 0.232), (-0.190, 0.205)))],
         [0.030, 0.043, 0.042, 0.028], 81, 1.0)
    drag([[(-0.125 - 0.012 * i, -0.090 - 0.052 * i), (-0.225, -0.110 - 0.054 * i),
           (-0.345 + 0.03 * i, -0.165 - 0.054 * i)] for i in range(2)], [0.028, 0.042, 0.040, 0.026], 91, 0.95)
    return c.image()


def paint_chin():
    """Our own mark: a spear that points down from under the lip, its blunt crossbar, a drop past each end."""
    c = Coat()
    k = {"load": 1.05, "dry": 0.45, "lanes": 6, "rough": 0.06}
    c.brush([(0.104, -0.372), (0, -0.377), (-0.104, -0.370)], [0.030, 0.034, 0.036, 0.034, 0.028], 80, ragged=0.10, **k)
    c.brush([(0, -0.384), (0.001, -0.44), (0, -0.500)], [0.030, 0.034, 0.108, 0.082, 0.050, 0.016], 82, ragged=0.03,
            **k)  # no lower: under the chin the image stretches down the neck like a drip
    c.dots([(0.143, -0.364)], 0.0135, 85)
    return c.image()


def paint_rune():
    """Our own sign, from no alphabet: a spear in an open diamond, a falling hook on each side, drops above."""
    c = Coat()
    k = {"load": 1.25, "dry": 0.36, "lanes": 5, "rough": 0.06, "ragged": 0.06}
    c.brush([(0, 0.366), (0.001, 0.27), (0, 0.186)], [0.006, 0.042, 0.032, 0.005], 90, **k)
    c.both([(0.026, 0.366), (0.098, 0.272)], [0.010, 0.032], 91, **k)
    c.both([(0.100, 0.276), (0.012, 0.146)], [0.033, 0.014], 92, **k)
    c.both([(0.108, 0.290), (0.160, 0.304), (0.200, 0.272), (0.204, 0.216)], [0.026, 0.030, 0.026, 0.005], 93, **k)
    c.dot(0, 0.402, 0.0150, 94)
    c.dots([(0.044, 0.396)], 0.0105, 95)
    c.dots([(0.152, 0.250)], 0.0120, 97)
    return c.image()


def paint_tribal():
    """The whole pattern: a crest on the forehead, blades round the eyes, thorns on the cheeks, the chin's point."""
    c = Coat()
    k = {"load": 1.08, "dry": 0.74, "lanes": 7, "rough": 0.06, "ragged": 0.20}  # the blades run dry at their tips
    # the forehead: a spearhead between two wings that sweep over the brows
    c.brush([(0, 0.400), (0, 0.30), (0, 0.120)], [0.006, 0.056, 0.036, 0.004], 100, **k)
    c.both([(0.036, 0.232), (0.120, 0.282), (0.235, 0.288), (0.345, 0.225)], [0.010, 0.046, 0.036, 0.005], 101, **k)
    c.both([(0.036, 0.300), (0.105, 0.342), (0.200, 0.348)], [0.008, 0.033, 0.004], 102, **k)
    # the nose: three bars
    for i, (z, w) in enumerate(((0.062, 0.046), (0.024, 0.040), (-0.014, 0.032))):
        c.brush([(w, z + 0.010), (0, z - 0.004), (-w, z + 0.010)], [0.005, 0.024, 0.005], 103 + i, **k)
    # the cheek: a blade from the temple down to the mouth's corner, thorns off its back
    c.both([(0.388, 0.085), (0.372, -0.045), (0.285, -0.128), (0.130, -0.150)], [0.008, 0.042, 0.054, 0.005], 107, **k)
    c.both([(0.372, -0.105), (0.325, -0.185), (0.195, -0.232)], [0.007, 0.041, 0.005], 108, **k)
    c.both([(0.335, -0.215), (0.285, -0.292), (0.172, -0.338)], [0.006, 0.035, 0.005], 109, **k)
    # the chin
    c.brush([(0, -0.352), (0, -0.43), (0, -0.545)], [0.008, 0.042, 0.004], 110, **k)
    c.both([(0.034, -0.372), (0.078, -0.408), (0.125, -0.392)], [0.006, 0.026, 0.004], 111, **k)
    c.both([(0.034, -0.425), (0.066, -0.455), (0.104, -0.446)], [0.006, 0.017, 0.004], 112, **k)
    c.dots([(0.075, 0.385), (0.120, 0.392), (0.162, 0.390)], [0.0095, 0.008, 0.0065], 113)
    c.dots([(0.118, -0.100), (0.158, -0.092), (0.198, -0.086)], [0.0085, 0.0075, 0.0065], 121)
    return c.image()


def paint_half():
    """Half the face laid on with long downward pulls; its edge a row of teeth, a bare line, a thin line with dots."""
    c = Coat()
    z = c.Z
    mid = 0.012 * np.sin(z * 9 + 0.6)  # the edge's own line
    r = np.random.default_rng(31)
    for i, x in enumerate((-0.332, -0.262, -0.296, -0.190, -0.125, -0.225, -0.060, -0.020)):
        top = 0.412 - 1.9 * max(-x - 0.16, 0) ** 1.5 + r.uniform(-0.012, 0.012)
        low = -0.510 + 1.25 * max(-x - 0.10, 0) ** 1.35 + r.uniform(-0.01, 0.02)
        w = r.uniform(0.105, 0.125)
        c.brush([(x, top), (x - 0.006, 0.05), (x * 0.95, low)], [w, w, w * 0.9], 130 + i, load=0.98, dry=0.40, lanes=13,
                rough=0.06, ragged=0.06, begin=0.05)
    tips = np.array([0.372, 0.262, 0.160, 0.052, -0.060, -0.395, -0.490])  # teeth, no two alike
    size = np.array([0.050, 0.058, 0.048, 0.052, 0.044, 0.050, 0.040])
    tooth = np.max([0.040 * q / 0.05 - np.abs(z - t) * 1.25 for t, q in zip(tips, size)], axis=0)
    tooth = np.maximum(tooth, -0.024) + 0.006 * (noise(z * 60, 1.5, 140) - 0.5)
    c.a = c.a * ss(-0.002, 0.003, mid + tooth - c.X)
    # the temple: the brush lifted off sideways, every bristle at its own place
    out = 0.352 + 0.050 * noise(z * 34, 3.5, 143) + 0.022 * noise(z * 95, 5.5, 144)
    out = out - 0.55 * np.maximum(-z - 0.20, 0)  # a narrow jaw would stretch it into a sliver
    c.a = c.a * (1 - ss(-0.004, 0.004, -c.X - out)) * (1 - 0.8 * ss(0.33, 0.39, -c.X) * ss(0.42, 0.62, noise(
        z * 130, c.X * 9, 145)))
    zz = np.linspace(0.392, -0.505, 12)
    c.brush(np.stack([0.066 + 0.012 * np.sin(zz * 9 + 0.6), zz], -1), [0.010, 0.017, 0.015, 0.017, 0.007], 141,
            load=1.2, dry=0.45, lanes=4, rough=0.12)
    for i, q in enumerate((0.317, 0.262, 0.211, -0.385, -0.440)):
        c.dot(0.100 + 0.012 * np.sin(q * 9 + 0.6), q, (0.0095, 0.0135, 0.0095, 0.0125, 0.0095)[i], 150 + i)
    lift = Coat()  # three fingertips pressed into the wet cheek, under the eye: bare dabs, no lines
    for i, (x, q, w) in enumerate(((-0.305, -0.128, 0.021), (-0.243, -0.160, 0.025), (-0.178, -0.178, 0.021))):
        lift.dot(x, q, w, 160 + i)
    c.a = c.a * (1 - 0.94 * lift.a / TOP)
    c.a, c.tone = c.a[:, ::-1], c.tone[:, ::-1]  # on the side the portraits show
    return c.image()


PAINTS = {f.__name__: functools.lru_cache(1)(f) for f in (paint_freckles, paint_stripes, paint_band, paint_cheeks,
                                                          paint_ash, paint_chin, paint_rune, paint_tribal, paint_half)}


def over(face, paint, color):
    p = np.asarray(PAINTS[paint](), float) / 255
    rgb = p[..., :3] * [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    top = Image.fromarray((np.dstack([rgb, p[..., 3]]) * 255 + 0.5).astype(np.uint8), "RGBA")
    return Image.alpha_composite(face, top)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                              "../../../art/zespol/kreator/malunki")
    os.makedirs(out, exist_ok=True)
    for name, make in PAINTS.items():
        make().save(os.path.join(out, name + ".png"), optimize=True)
        print(name, os.path.getsize(os.path.join(out, name + ".png")) // 1024, "KB")
