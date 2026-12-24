"""Leaves of the outfit "Druid Jesieni" (postac.druid_jesieni): lobed outlines (oak, maple, birch), leaf meshes that follow a cloth
grid (every point takes the grid's own shape and skin weights, so nothing cuts through the cloth), their painted texture
and the painted leaf litter that lies under them.

An outline is a list of (t along the leaf 0..1, w across, in leaf lengths) for the right half, stem first.
"""

import math
import random

import bpy  # noqa: F401,I001 (first: bpy as a module brings mathutils)
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

import numpy as np

from PIL import Image, ImageDraw, ImageFilter

from druid_jesieni_kit import mix, noise
from uczen_akademii import G, P, Piece, interp

HALF = {
    "oak": [(0.0, 0.014), (0.15, 0.030), (0.20, 0.115), (0.29, 0.120), (0.345, 0.066), (0.42, 0.205), (0.525, 0.225), (0.575, 0.105),
            (0.655, 0.245), (0.77, 0.235), (0.80, 0.118), (0.90, 0.135), (1.0, 0.045)],
    "maple": [(0.0, 0.014), (0.20, 0.022), (0.105, 0.215), (0.225, 0.255), (0.215, 0.375), (0.335, 0.350), (0.475, 0.520), (0.505, 0.330), (0.600, 0.315),
              (0.545, 0.150), (0.715, 0.235), (0.765, 0.130), (1.0, 0.0)],
    "birch": [(0.0, 0.014), (0.16, 0.030), (0.27, 0.210), (0.44, 0.245), (0.62, 0.190), (0.80, 0.090), (1.0, 0.0)],
}
RIB = {"oak": (0.0, 0.20, 0.45, 0.72, 1.0), "maple": (0.0, 0.22, 0.55, 1.0), "birch": (0.0, 0.32, 0.64, 1.0)}
SKIP = {"oak": (3, 6, 9), "maple": (3, 8), "birch": (3,)}  # points of the half outline the back does without
VEINS = {  # secondary veins from the rib (t) to a lobe's tip
    "oak": [(0.15, (0.25, 0.115)), (0.31, (0.47, 0.215)), (0.52, (0.71, 0.240)), (0.72, (0.88, 0.125))],
    "maple": [(0.20, (0.465, 0.500)), (0.20, (0.165, 0.235)), (0.20, (0.215, 0.360)), (0.52, (0.705, 0.225)), (0.40, (0.59, 0.31))],
    "birch": [(0.18, (0.34, 0.215)), (0.32, (0.50, 0.215)), (0.48, (0.65, 0.165)), (0.62, (0.78, 0.095))],
}


def outline(kind):
    h = HALF[kind]
    left = [(t, -w) for t, w in reversed(h)]
    if h[-1][1] == 0:
        left = left[1:]
    return h + left


def _tri(kind):
    """(points (t, w), front triangles with the rib raised in them, back triangles on the outline only)."""
    o = outline(kind)
    n = len(o)
    rib = [(t, 0.0) for t in RIB[kind][1:-1]]
    e = [(i, (i + 1) % n) for i in range(n)]
    f1 = delaunay_2d_cdt([Vector(q) for q in o + rib], e, [], 1, 1e-6)
    keep = [i for i in range(n) if min(i, n - i) not in SKIP[kind]] if HALF[kind][-1][1] == 0 else [i for i in range(n) if min(i, n - 1 - i) not in SKIP[kind]]
    m = len(keep)
    f2 = delaunay_2d_cdt([Vector(o[i]) for i in keep], [(i, (i + 1) % m) for i in range(m)], [], 1, 1e-6)
    assert len(f1[0]) == n + len(rib) and len(f2[0]) == m
    return o + rib, [tuple(f) for f in f1[2]], [tuple(keep[i] for i in f) for f in f2[2]]


_CACHE = {}


def shape(kind):
    if kind not in _CACHE:
        _CACHE[kind] = _tri(kind)
    return _CACHE[kind]


class Leaf(Piece):
    """A free mesh with planar UVs in its own (shared) rectangle."""

    def __init__(self, name, layer, style, kind, L, verts, faces, tw, weights, inside):
        self.tw, self.leaf_kind, self.L = tw, kind, L
        super().__init__(name, layer, "leaf", style, weights, verts=verts, faces=faces, inside=inside, share=style)
        self.kind = "leaf"
        self.measure()

    def measure(self):
        self.kind = "leaf"
        wm = max(w for _, w in HALF[self.leaf_kind])
        self.W, self.H = 2 * wm * 0.46, 0.46  # one size for the whole share: the first one in sets the rectangle


def build_leaf(p, size, slot_index):
    x, y, w, h = p.rect
    wm = max(q for _, q in HALF[p.leaf_kind])
    uv = [((x + (0.5 + q / (2 * wm)) * w) / size, 1.0 - (y + (1.0 - t) * h) / size) for t, q in p.tw]
    return list(p.verts), list(p.faces), [[uv[k] for k in f] for f in p.faces], [slot_index[p.slot]] * len(p.faces)


_prev = G.build_piece


def _build(p, size, slot_index):
    return build_leaf(p, size, slot_index) if p.kind == "leaf" else _prev(p, size, slot_index)


G.build_piece = _build


def solid(kind, pts, normals, back, thick=0.010):
    """Vertices and faces from the bent points of the front; the back shares the outline (no rim gap)."""
    tw, f, b = shape(kind)
    n = len(outline(kind))

    def turn(t):  # front faces look along the normal
        a, c, d = (pts[k] for k in t)
        return t if (c - a).cross(d - a).dot(normals[t[0]] + normals[t[1]] + normals[t[2]]) > 0 else t[::-1]
    f = [turn(t) for t in f]
    if not back:
        return list(pts), f, list(tw)
    v = list(pts) + [pts[k] - normals[k] * thick for k in range(n)]
    b = [tuple(n_ + len(pts) for n_ in turn(t)[::-1]) for t in b]
    return v, f + b, list(tw) + list(tw[:n])


def curl(r, t, w, cup, bend, twist):
    """Height of a leaf's point over its plane (leaf lengths): lobes up off the rib, tip bent, a twist, a dry wave."""
    return cup * (abs(w) / 0.25) ** 1.3 + bend * t * t + twist * w * (t - 0.2) + 0.020 * math.sin(9 * t + r) * (abs(w) / 0.25)


class Surf:
    """A cloth grid as a surface: position, outward normal and weights at (column, studs up from the hem)."""

    def __init__(self, piece, inside):
        self.p, self.inside = piece, inside
        self.C, self.R = len(piece.rows[0]), len(piece.rows)
        self.s = [v * piece.H for v in piece.row_v]
        self.wt = [[piece.weights(q) for q in row] for row in piece.rows]
        self.H = piece.H

    def cell(self, c, s):
        c = max(0.0, min(self.C - 1.001, c))
        j = max(0.0, min(self.R - 1.001, interp(s, self.s, list(range(self.R)))))
        return int(c), int(j), c - int(c), j - int(j)

    def on(self, c, s):
        i, j, fc, fj = self.cell(c, s)
        a = self.p.rows
        return (a[j][i] * (1 - fc) + a[j][i + 1] * fc) * (1 - fj) + (a[j + 1][i] * (1 - fc) + a[j + 1][i + 1] * fc) * fj

    def at(self, c, s):
        if s < 0:  # past the hem: straight on
            d = self.on(c, 0.0) - self.on(c, 0.10)
            return self.on(c, 0.0) + d.normalized() * -s
        e = self.C - 1.001
        if c < 0 or c > e:
            k = 0.0 if c < 0 else e
            d = self.on(k, s) - self.on(k + (0.5 if c < 0 else -0.5), s)
            return self.on(k, s) + d * (abs(c - k) / 0.5)
        return self.on(c, s)

    def normal(self, c, s):
        s = max(0.03, min(self.H - 0.03, s))
        n = (self.at(c + 0.4, s) - self.at(c - 0.4, s)).cross(self.at(c, s + 0.12) - self.at(c, s - 0.12)).normalized()
        q = self.on(c, s) - self.inside
        return n if n.dot(q) > 0 else -n

    def step(self, s):
        """Studs per column at height s."""
        i, j, _, fj = self.cell(1, s)
        return (self.p.row_len[j] * (1 - fj) + self.p.row_len[j + 1] * fj) / (self.C - 1)

    def scale(self, c, s):
        """(studs per column, studs per unit of s) at a spot: the columns over the shoulders are much longer than the middle one."""
        s = max(0.08, min(self.H - 0.08, s))
        c = max(0.5, min(self.C - 1.5, c))
        return (self.on(c + 0.5, s) - self.on(c - 0.5, s)).length, (self.on(c, s + 0.08) - self.on(c, s - 0.08)).length / 0.16

    def weights(self, c, s):
        i, j, fc, fj = self.cell(c, s)
        w = {}
        for jj, ii, k in ((j, i, (1 - fc) * (1 - fj)), (j, i + 1, fc * (1 - fj)), (j + 1, i, (1 - fc) * fj), (j + 1, i + 1, fc * fj)):
            for b, v in self.wt[jj][ii].items():
                w[b] = w.get(b, 0.0) + v * k
        return w


def by_nearest(verts, wts):
    def f(q):
        return wts[min(range(len(verts)), key=lambda k: (verts[k] - q).length_squared)]
    return f


def lay_on(surf, name, layer, style, kind, c0, s0, L, turn, off, lift, cup, bend, twist, seed, back=True, one_weight=False):
    """A leaf on the cloth: stem at (c0, s0), pointing down the cloth turned by `turn` degrees; off = height over the cloth at the
    stem, lift = how much higher the tip lies."""
    a = math.radians(turn)
    ca, sa = math.cos(a), math.sin(a)
    st, sk = surf.scale(c0, s0 - 0.3 * L)
    pts, nrm, wts = [], [], []
    for t, w in shape(kind)[0]:
        dn, sd = (t * ca - w * sa) * L, (t * sa + w * ca) * L
        c, s = c0 + sd / st, s0 - dn / sk
        s = s if s > 0 else s * sk
        n = surf.normal(c, s)
        pts.append(surf.at(c, s) + n * max(off * 0.6, off + lift * t + L * curl(seed, t, w, cup, bend, twist)))
        nrm.append(n)
        wts.append(surf.weights(c, s))
    v, f, tw = solid(kind, pts, nrm, back)
    if one_weight:
        k = sorted(range(len(pts)), key=lambda q: abs(shape(kind)[0][q][0] - 0.35))[0]
        wt = (lambda w0: (lambda q: w0))(wts[k])
    else:
        wt = by_nearest(v, wts + wts)
    mid = sum(pts, Vector()) / len(pts)
    return Leaf(name, layer, style, kind, L, v, f, tw, wt, mid - nrm[0] * 0.2)


def free(name, layer, style, kind, base, d, n, L, cup, bend, twist, seed, wt, back=True):
    """A leaf standing free: stem at base, along d, its face towards n."""
    d = d.normalized()
    n = (n - d * n.dot(d)).normalized()
    s = d.cross(n).normalized()
    pts = [base + d * (t * L) + s * (w * L) + n * (L * curl(seed, t, w, cup, bend, twist)) for t, w in shape(kind)[0]]
    v, f, tw = solid(kind, pts, [n] * len(pts), back)
    return Leaf(name, layer, style, kind, L, v, f, tw, wt, base - n * 0.2)


# ---------------------------------------------------------------------------------------------------------------
# painting


def lay_leaf(kind, col, light, dark, seed=1, spots=16, green=None):
    """One leaf's face: drier and darker towards the edge, a pale rib and veins (raised), a lit edge, rust spots."""
    def f(cv):
        wm = max(w for _, w in HALF[kind])
        rnd = random.Random(seed)

        def px(t, w):
            return ((0.5 + w / (2 * wm)) * cv.w, (1 - t) * cv.h)
        m = Image.new("L", (cv.w, cv.h), 0)
        ImageDraw.Draw(m).polygon([px(t, w) for t, w in outline(kind)], fill=255)
        soft = np.asarray(m.filter(ImageFilter.GaussianBlur(cv.w * 0.075)), np.float32) / 255.0
        rim = np.asarray(m.filter(ImageFilter.GaussianBlur(cv.w * 0.022)), np.float32) / 255.0
        n, n2 = noise(cv, 0.10, seed), noise(cv, 0.025, seed + 1)
        core = np.clip((soft - 0.52) * 2.3 + 0.28 * n, 0, 1)
        base = P.hexf(col)[None, None, :]
        cv.img[:] = base * (1 + 0.09 * n[..., None] + 0.07 * n2[..., None])
        mix(cv, core * 0.62, light, False)
        mix(cv, np.clip(1 - soft * 1.55 + 0.30 * n, 0, 1) * 0.70, dark, False)
        if green:
            mix(cv, np.clip(1 - np.abs(cv.U - 0.5) * 3.2 + 0.5 * n, 0, 1) * np.clip(1.15 - cv.V * 1.3, 0, 1) * 0.60, green, False)
        # the blade puffs up between the veins
        for side in (-1, 1):
            for t0, (t1, w1) in VEINS[kind]:
                (x0, y0), (x1, y1) = px(t0, 0), px(t1, side * w1)
                xx, yy = cv.U * cv.w, (1 - cv.V) * cv.h
                dx, dy = x1 - x0, y1 - y0
                ln = math.hypot(dx, dy)
                k = np.clip(((xx - x0) * dx + (yy - y0) * dy) / (ln * ln), 0, 1)
                d = np.hypot(xx - x0 - dx * k, yy - y0 - dy * k) / cv.w
                w = 0.016 * (1.3 - 0.8 * k)
                g = np.exp(-(d / w) ** 2) * (k < 0.99)
                cv.mul(1 - 0.24 * np.exp(-((d - 2.4 * w) / (1.5 * w)) ** 2))
                mix(cv, g * 0.62, light, False)
                cv.mul(1 + 0.12 * g)
                cv.hgt = np.maximum(cv.hgt, g * 0.55)
        r = np.exp(-((cv.U - 0.5) / (0.020 * (1.6 - cv.V))) ** 2) * (cv.V < 0.95)
        mix(cv, r * 0.75, light, False)
        cv.mul(1 + 0.10 * r)
        cv.hgt = np.maximum(cv.hgt, r * 0.9)

        def draw(d):
            for _ in range(spots):
                x, y, q = rnd.uniform(0, cv.w), rnd.uniform(0, cv.h * 0.85), rnd.uniform(0.008, 0.026) * cv.w
                d.ellipse((x - q, y - q * rnd.uniform(0.7, 1.4), x + q, y + q), fill=P.rgb8(P.hexf(dark)) + (rnd.randint(70, 160),))
        cv.overlay(draw, relief=0.0)
        mix(cv, np.exp(-((rim - 0.62) / 0.14) ** 2) * 0.45, light, False)  # the dry, lit edge
        cv.mul(0.60 + 0.40 * np.clip(cv.V / 0.34, 0, 1))  # the shadow of the leaves above
    return f


def paint_frame(surf, c, s):
    """(su, sv, M): the painter's coordinates of a spot of the cloth and how a step on the cloth (across, up) moves them. The grid
    leans towards the open edges of a flared skirt: a leaf painted without this came out slanted and stretched."""
    e = 0.05

    def at(c, s):
        i, j, fc, fj = surf.cell(c, s)
        a = [surf.p.row_cum[k][i] * (1 - fc) + surf.p.row_cum[k][i + 1] * fc - surf.p.row_len[k] / 2 for k in (j, j + 1)]
        return a[0] * (1 - fj) + a[1] * fj
    pa = (surf.on(c + e, s) - surf.on(c - e, s)) / (2 * e)
    pb = (surf.on(c, s + e) - surf.on(c, s - e)) / (2 * e)
    ua, ub = (at(c + e, s) - at(c - e, s)) / (2 * e), (at(c, s + e) - at(c, s - e)) / (2 * e)
    x = pa.normalized()
    up = pb - x * pb.dot(x)
    b = 1 / up.length
    return at(c, s), s, (ua / pa.length, -pb.dot(x) * b / pa.length * ua + b * ub, 0.0, b)


def poly(kind, cv, su, sv, L, a, k=1.0, M=(1, 0, 0, 1)):
    """The outline as pixels of a canvas: stem at (su, sv), pointing down turned by a (radians), grown by k round its middle."""
    ca, sa = math.cos(a), math.sin(a)
    out = []
    for t, w in outline(kind):
        t, w = 0.5 + (t - 0.5) * k, w * k
        x, y = (t * sa + w * ca) * L, -(t * ca - w * sa) * L
        out.append(cv.px(su + M[0] * x + M[1] * y, sv + M[2] * x + M[3] * y))
    return out


def stamp(d, cv, kind, su, sv, L, a, col, light, dark, shadow=0.6, veins=True, thread=False, M=(1, 0, 0, 1)):
    """A small painted leaf with its shadow, lit edge and veins."""
    o = 0.018 * cv.ppu
    if shadow:
        d.polygon([(x + o * 0.6, y + o) for x, y in poly(kind, cv, su, sv, L, a, 1.04, M)], fill=(20, 14, 10, int(255 * shadow)))
    d.polygon(poly(kind, cv, su, sv, L, a, 1.0, M), fill=P.rgb8(P.hexf(dark)))
    d.polygon(poly(kind, cv, su, sv, L, a, 0.93 if not thread else 0.90, M), fill=P.rgb8(P.hexf(col)))
    ca, sa = math.cos(a), math.sin(a)

    def q(t, w):
        x, y = (t * sa + w * ca) * L, -(t * ca - w * sa) * L
        return cv.px(su + M[0] * x + M[1] * y, sv + M[2] * x + M[3] * y)
    c = P.rgb8(P.hexf(light))
    wd = max(1, int(0.011 * cv.ppu))
    d.line([q(-0.10, 0.01), q(0.45, 0), q(0.93, 0)], fill=c, width=wd)
    if veins:
        for t0, (t1, w1) in VEINS[kind]:
            for s in (-1, 1):
                d.line([q(t0, 0), q(t0 + (t1 - t0) * 0.85, s * w1 * 0.85)], fill=c, width=max(1, wd - 1))


def litter(surf, cols, L=(0.26, 0.40), step=0.17, seed=5):
    """A bed of painted leaves over the whole cloth, hem first, so the upper ones lie on the lower: items for lay_falling."""
    r = random.Random(seed)
    out = []
    s = 0.0
    while s < surf.H + 0.14:
        c = r.uniform(0, 0.5)
        while c < surf.C - 1:
            w, h = surf.scale(c, s)
            for q in range(max(1, int(round(h)))):  # a long column takes more leaves
                a, b = min(surf.C - 1.1, max(0.1, c + r.uniform(-0.1, 0.1))), max(0.06, min(surf.H - 0.06, s + r.uniform(-0.05, 0.05) + q * 0.5 * step))
                su, sv, M = paint_frame(surf, a, b)
                out.append((su, sv, r.uniform(*L), r.uniform(-50, 50), r.choice(("oak", "oak", "maple", "birch")), r.choice(cols), M))
            c += step * r.uniform(0.85, 1.3) / w
        s += step
    return out


def lay_falling(items, seed=3, wear=0.35, thread=True, shadow=0.45):
    """Leaves sewn on the cloth (applique): items = [(su, sv, L, turn deg, kind, (col, light, dark), M)]."""
    def f(cv):
        cv.overlay(lambda d: [stamp(d, cv, k, su, sv, L, math.radians(t), *c, shadow, True, thread, M) for su, sv, L, t, k, c, M in items], relief=0.55 if thread else 0.35)
        cv.mul(1 - wear * 0.25 * np.clip(noise(cv, 0.05, seed), 0, 1))
    return f
