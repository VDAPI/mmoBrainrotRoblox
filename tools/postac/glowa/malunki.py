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

    def scrape(self, pts, width, seed, k=0.9):
        """A finger drawn through the wet paint: skin again, a thin film left."""
        o = Coat()
        o.brush(pts, width, seed, load=1.15, dry=0.25, lanes=5, ragged=0.1)
        self.a = self.a * (1 - k * o.a / TOP)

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
        z = r.uniform(-0.40, 0.36) if far else -0.072 + r.normal(0, 0.038) - 0.55 * max(abs(x) - 0.13, 0) ** 2
        size = r.choice((0.0058, 0.0085, 0.0122), p=(0.42, 0.38, 0.20)) * r.uniform(0.85, 1.15)
        size *= 0.65 if far else 1
        if abs(x) > 0.36 or any(np.hypot(x - a, z - b) < 0.9 * (size + q) + 0.003 for a, b, q in placed):
            continue
        placed.append((x, z, size))
        fade = 1 - 0.55 * ss(0.22, 0.36, abs(x))
        m = c.blob(x, z, size * r.uniform(1.0, 1.35), size * r.uniform(0.85, 1.05), 0.35)
        m = m * (0.8 + 0.4 * (c.grain - 0.5))
        c.put(np.s_[:, :], m * r.uniform(0.45, 0.88) * fade, r.uniform(0.50, 0.66))
    return c.image(0.010)


def paint_stripes():
    """War stripes: three fingers of one hand drawn from beside the nose down across the cheek, dry at the jaw."""
    c = Coat()
    for i, (a, b, w) in enumerate((((0.112, -0.062), (0.388, -0.150), 0.046), ((0.118, -0.125), (0.372, -0.238), 0.050),
                                   ((0.152, -0.196), (0.322, -0.330), 0.042))):
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.012)
        c.both([a, mid, b], [0.8 * w, w, w, 0.75 * w], 20 + i, load=0.98, dry=0.62, lanes=8, ragged=0.30)
    return c.image()


def paint_band():
    """One wide brush from temple to temple, the eyes left bare; fingertips drew it down over the cheeks."""
    c = Coat()
    for i, (x, l) in enumerate(((0.305, 0.062), (0.250, 0.105), (0.196, 0.068), (-0.215, 0.060), (-0.268, 0.095),
                                (-0.322, 0.070))):
        c.brush([(x, -0.020), (x * 1.01, -0.066 - l)], [0.036, 0.034, 0.022], 47 + i, load=1.0, dry=0.62, lanes=6,
                ragged=0.35)
    c.brush([(0.400, 0.058), (0.2, 0.040), (0, 0.028), (-0.2, 0.040), (-0.400, 0.058)],
            [0.165, 0.205, 0.200, 0.205, 0.165], 41, load=1.0, dry=0.42, lanes=17, rough=0.05, ragged=0.10, begin=0.04)
    c.brush([(-0.385, 0.030), (-0.2, 0.012), (0, 0.004), (0.2, 0.012), (0.370, 0.036)], [0.14, 0.19, 0.20, 0.19, 0.12],
            43, load=0.70, dry=0.40, lanes=19, rough=0.07, ragged=0.16, k=0.85, begin=0.07)
    return c.image()


def paint_cheeks():
    """A hunter's marks: two short, fat slashes of a thumb on each cheekbone, rising outwards, a thin one beside."""
    c = Coat()
    for i, (x, w, l) in enumerate(((0.166, 0.060, 0.076), (0.256, 0.054, 0.068), (0.330, 0.024, 0.050))):
        z = -0.170 + 0.18 * (x - 0.17)
        c.both([(x + 0.55 * l, z + l), (x + 0.05 * l, z), (x - 0.62 * l, z - l)], [0.8 * w, w, 0.55 * w], 60 + i,
               load=1.08, dry=0.62, lanes=6, ragged=0.20, rough=0.08)
    return c.image()


def paint_ash():
    """Ash wiped with the palm: soft, streaked, uneven, on one side more; flakes that stayed."""
    c = Coat()

    def smear(pts, width, seed, k, lanes=8, load=0.62, dry=0.35):
        o = Coat()
        o.brush(pts, width, seed, load=load, dry=dry, lanes=lanes, rough=0.10, ragged=0.60, tone=0.86,
                begin=0.09)
        soft = 0.75 * c.blur(o.a, 0.030) + 0.45 * c.blur(o.a, 0.007) + 0.14 * o.a
        cloud = 0.42 + 0.80 * noise(c.X * 14, c.Z * 14, seed + 60)
        c.put(np.s_[:, :], np.clip(soft * cloud * k, 0, 1), 0.72 + 0.22 * noise(c.X * 30, c.Z * 30, seed + 61))

    smear([(0.085, -0.045), (0.215, -0.100), (0.330, -0.190), (0.385, -0.285)], [0.05, 0.13, 0.15, 0.08], 71, 1.05)
    smear([(0.120, -0.150), (0.220, -0.215), (0.300, -0.320)], [0.04, 0.10, 0.07], 72, 0.95)
    smear([(-0.250, 0.275), (-0.04, 0.325), (0.215, 0.270)], [0.05, 0.125, 0.06], 73, 1.0)
    smear([(-0.110, -0.105), (-0.225, -0.130), (-0.355, -0.100)], [0.05, 0.10, 0.05], 74, 0.95)
    smear([(-0.110, -0.395), (0.02, -0.425), (0.150, -0.395)], [0.04, 0.085, 0.05], 75, 0.95)
    smear([(-0.020, 0.075), (-0.005, -0.030), (0.012, -0.105)], [0.03, 0.06, 0.05], 76, 0.85)
    r = np.random.default_rng(5)
    for cx, cz, sx, sz, n in ((0.25, -0.16, 0.07, 0.07, 26), (-0.02, 0.31, 0.12, 0.035, 18),
                              (-0.25, -0.11, 0.06, 0.04, 14), (-0.03, -0.41, 0.06, 0.02, 8)):
        for _ in range(n):
            q = r.uniform(0.002, 0.0062)
            c.put(np.s_[:, :], c.blob(cx + r.normal(0, sx), cz + r.normal(0, sz), q, q * r.uniform(0.5, 1), 0.5)
                  * r.uniform(0.5, 0.95), r.uniform(0.62, 0.98))
    return c.image()


def paint_chin():
    """One broad stripe of a flat brush from the lip over the chin, two thin lines and a drop on each side of it."""
    c = Coat()
    c.brush([(0.001, -0.340), (0, -0.42), (0.001, -0.515)], [0.092, 0.090, 0.082], 80, load=0.98, dry=0.50, lanes=10,
            ragged=0.25, begin=0.015)
    c.both([(0.068, -0.352), (0.069, -0.42), (0.064, -0.495)], [0.015, 0.018, 0.008], 81, load=1.15, dry=0.40, lanes=4)
    c.both([(0.101, -0.362), (0.104, -0.41), (0.098, -0.462)], [0.013, 0.016, 0.006], 83, load=1.15, dry=0.40, lanes=4)
    c.dots([(0.137, -0.392)], 0.0125, 85)
    return c.image()


def paint_rune():
    """Our own sign, from no alphabet: a spear between two open brackets, a thorn on each, three drops above."""
    c = Coat()
    k = {"load": 1.25, "dry": 0.30, "lanes": 5, "rough": 0.06, "ragged": 0.05}
    c.brush([(0, 0.372), (0.001, 0.25), (0, 0.096)], [0.006, 0.040, 0.032, 0.004], 90, **k)
    c.both([(0.028, 0.356), (0.096, 0.268)], [0.010, 0.032], 91, **k)
    c.both([(0.098, 0.272), (0.032, 0.172)], [0.033, 0.008], 92, **k)
    c.both([(0.112, 0.294), (0.184, 0.340)], [0.031, 0.004], 93, **k)
    c.dot(0, 0.402, 0.0150, 94)
    c.dots([(0.044, 0.392)], 0.0105, 95)
    c.dots([(0.146, 0.262)], 0.0115, 97)
    return c.image()


def paint_tribal():
    """The whole pattern: a crest on the forehead, blades round the eyes, thorns on the cheeks, the chin's point."""
    c = Coat()
    k = {"load": 1.10, "dry": 0.40, "lanes": 5, "rough": 0.05, "ragged": 0.05}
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
                rough=0.06, ragged=0.12, begin=0.05)
    tips = np.array([0.372, 0.262, 0.160, 0.052, -0.060, -0.395, -0.490])  # teeth, no two alike
    size = np.array([0.050, 0.058, 0.048, 0.052, 0.044, 0.050, 0.040])
    tooth = np.max([0.040 * q / 0.05 - np.abs(z - t) * 1.25 for t, q in zip(tips, size)], axis=0)
    tooth = np.maximum(tooth, -0.024) + 0.006 * (noise(z * 60, 1.5, 140) - 0.5)
    c.a = c.a * ss(-0.002, 0.003, mid + tooth - c.X)
    zz = np.linspace(0.392, -0.505, 12)
    c.brush(np.stack([0.066 + 0.012 * np.sin(zz * 9 + 0.6), zz], -1), [0.010, 0.017, 0.015, 0.017, 0.007], 141,
            load=1.2, dry=0.45, lanes=4, rough=0.12)
    for i, q in enumerate((0.317, 0.262, 0.211, -0.385, -0.440)):
        c.dot(0.100 + 0.012 * np.sin(q * 9 + 0.6), q, (0.0095, 0.0135, 0.0095, 0.0125, 0.0095)[i], 150 + i)
    for i, (a, b) in enumerate((((-0.165, -0.098), (-0.330, -0.225)), ((-0.150, -0.150), (-0.295, -0.268)),
                                ((-0.142, -0.203), (-0.255, -0.306)))):  # three fingers through the wet cheek
        c.scrape([a, ((a[0] + b[0]) / 2 - 0.006, (a[1] + b[1]) / 2 + 0.010), b], [0.012, 0.020, 0.009], 160 + i)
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
