"""Ksiezycowy Jelen (postac.stag_moon, mountskin_stag_moon): the ritual harness of a night forest. Signature: silver chains strung between
the antlers carry the phases of the moon, and a navy croup cloth is cut as a crescent round the tail, its horns stand off the thighs,
birches embroidered in silver grow up them. Up close: a map of the stars on the saddle flap, a moonstone in a crescent on the breast
strap, small silver bells, birch leaves of silver over the shoulders, reins with studs.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I jelen_ksiezyc.py --variant v4 --out DIR [--only sheet,close,...] [--fast]

v1a = one long chain from antler to antler with seven small moons (kept for comparison); v4 = the set: a small full moon between two half moons on the
chain, a big open crescent on a drop from each antler, where it shows on both sides of a caped rider. The chains go with the head bone alone; the antlers of the animal are not touched. Saddle, girth, stirrups and the leather over the old tack come from
jelen_baza.py. The look keeps its `sparkle` effect on Head_1; the set has no light of its own, only a faint emissive map on the moons."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import jelen_baza as J  # noqa: E402
from jelen_baza import CX, K, P, lay_grain, lay_panel, lay_seat_rim, leather, tall_collar  # noqa: E402
import warg_cien as C  # noqa: E402  (its silver, blades, stones and the GLB with an emissive map)
from warg_cien import silver, spline, segs  # noqa: E402
from kon_baza import lay_light_rim, lay_pads, lay_quilt  # noqa: E402

NAVY, NAVY_D, NAVY_L = "#2A2F5A", "#151933", "#46508C"
COAT = "#5C929D"
MOON, MOON_E, MOON_D = "#C9D3F2", "#F4F7FF", "#6E7BA8"
HIDE, HIDE_D, HIDE_L, THREAD = "#2B2E4A", "#1B1D33", "#6A74A0", "#B9C4E6"


def noise(cv, size, seed):
    return P.value_noise(cv.h, cv.w, max(2, cv.ppu * size), np.random.default_rng(seed))


def flat(col=NAVY, layers=(), **kw):
    return dict(dict(kind="cloth", col=col, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, layers=list(layers)), **kw)


# ---------------------------------------------------------------------------------------------------------- the cloth
#  along the crescent, s 0 the spine .. 1 the point of the horn: its length and its width there in studs (filled by MoonStag.cloth)
CUT = dict(s=np.linspace(0, 1, 9), wide=np.ones(9), long=3.0)


def studs(cv):
    """Real places on one half of the crescent: x along it from the spine, y across it from its front edge, w = its width there."""
    w = np.interp(cv.U, CUT["s"], CUT["wide"])
    return cv.U * CUT["long"], cv.V * w, w


def lay_velvet(seed=3):
    """Night-blue velvet: soft light on the folds, darker toward the horn, a nap that turns pale where hands stroke it."""
    def f(cv):
        x, y, w = studs(cv)
        n, q = noise(cv, 0.22, seed), noise(cv, 0.02, seed + 1)
        cv.img = np.broadcast_to(P.hexf("#242A55"), cv.img.shape).astype(np.float32).copy()
        fold = np.sin(x * 9 + 1.8 * n)
        cv.img = L.mix(cv.img, NAVY_L, 0.28 * smooth(0.1, 0.95, fold + 0.3 * n))
        cv.img = L.mix(cv.img, NAVY_D, 0.55 * smooth(-0.1, -0.95, fold + 0.3 * n))
        cv.mul(1 + 0.07 * q)
        cv.hgt = 0.5 * fold + 0.10 * q
    return f


def put(cv, k, col=MOON, rise=0.9, shade=0.45):
    """Embroidery: thread `k` in `col`, a dark line round it, raised."""
    k = np.clip(k, 0, 1).astype(np.float32)
    cv.mul(1 - shade * np.clip(K.blur(k, max(1.0, cv.ppu * 0.014)) * 2.2 - k, 0, 1))
    cv.img = L.mix(cv.img, col, k)
    cv.hgt = cv.hgt + rise * k


def tree(rng, x0, y0, x1, y1, r0):
    """A birch between two points: the trunk's line, boughs as polylines with their width, leaves (x, y, angle, size)."""
    f = np.linspace(0, 1, 9)
    d = np.array([x1 - x0, y1 - y0])
    ln = np.hypot(*d)
    e = d / ln
    p = np.array([-e[1], e[0]])
    trunk = np.array([x0, y0]) + f[:, None] * d + (0.018 * np.sin(f * 7 + rng.uniform(0, 6)))[:, None] * p
    boughs, leaves = [(trunk, r0, r0 * 0.30)], []
    for i, g in enumerate(np.linspace(0.34, 0.97, 9)):
        side = 1 if i % 2 else -1
        o = np.array([np.interp(g, f, trunk[:, k]) for k in (0, 1)])
        up = math.radians(rng.uniform(34, 50))
        b = ln * rng.uniform(0.20, 0.27) * (1.18 - 0.75 * g)
        t = np.linspace(0, 1, 7)
        dr = e * math.cos(up) + p * side * math.sin(up)
        bough = o + dr * (b * t)[:, None] + (p * side - e * 0.9) * (0.30 * b * t ** 2.4)[:, None]  # the ends hang down
        boughs.append((bough, r0 * 0.40, r0 * 0.12))
        for u in np.linspace(0.40, 1.0, 5):
            q = np.array([np.interp(u, t, bough[:, k]) for k in (0, 1)])
            s = rng.choice((-1, 1))
            leaves.append((*(q + p * s * 0.022 + e * rng.uniform(-0.012, 0.012)), rng.uniform(0, 6.28), rng.uniform(0.020, 0.030)))
    return boughs, leaves


def lay_birches():
    """Two birches on each horn: their roots at its point, their crowns by the spine; pale trunks with black marks, silver leaves, stars
    between them."""
    def f(cv):
        rng = np.random.default_rng(11)
        x, y, w = studs(cv)
        lg = CUT["long"]
        at = lambda s, q: (s * lg, q * float(np.interp(s, CUT["s"], CUT["wide"])))  # noqa: E731
        wood, mark, leaf = np.zeros_like(x), np.zeros_like(x), np.zeros_like(x)
        n = noise(cv, 0.03, 9)
        for (a, b, r0) in ((at(0.90, 0.52), at(0.36, 0.34), 0.040), (at(0.80, 0.66), at(0.20, 0.70), 0.032)):
            boughs, leaves = tree(rng, *a, *b, r0)
            for j, (pl, wa, wb) in enumerate(boughs):
                ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pl, axis=0), axis=1))])
                for i, (p0, p1) in enumerate(zip(pl, pl[1:])):
                    d = p1 - p0
                    t = np.clip(((x - p0[0]) * d[0] + (y - p0[1]) * d[1]) / (d @ d), 0, 1)
                    g = np.hypot(x - p0[0] - t * d[0], y - p0[1] - t * d[1])
                    r = wa + (wb - wa) * (ln[i] + t * (ln[i + 1] - ln[i])) / ln[-1]
                    on = smooth(r + 0.006, r - 0.004, g)
                    wood = np.maximum(wood, on)
                    if j == 0:  # black marks across the bark
                        z = ln[i] + t * (ln[i + 1] - ln[i])
                        c = np.floor(z / 0.062)
                        h = np.modf(np.abs(np.sin(c * 91.7 + r0 * 900)) * 437.5)[0]
                        side = ((x - p0[0]) * -d[1] + (y - p0[1]) * d[0]) * np.where(h > 0.5, 1, -1)
                        mark = np.maximum(mark, on * (np.abs(z / 0.062 - c - 0.5) < 0.16 + 0.10 * h) * (side > -r * 0.02 * np.hypot(*d) - (h - 0.5) * 0.03))
            for lx, ly, an, s in leaves:
                u, v = (x - lx) * math.cos(an) + (y - ly) * math.sin(an), -(x - lx) * math.sin(an) + (y - ly) * math.cos(an)
                leaf = np.maximum(leaf, smooth(1.12, 0.85, np.abs(u) / s + (v / (s * 0.52)) ** 2))
        put(cv, wood, "#9DABD8", 0.9, 0.3)
        cv.img = L.mix(cv.img, "#1A1E38", mark * 0.92)
        put(cv, leaf * (1 - wood), "#7C8AC2", 0.7, 0.25)
        for _ in range(60):  # stars in the free places
            a, b, s = rng.uniform(0.02, 0.86), rng.uniform(0.2, 0.8), rng.choice((0.012, 0.016, 0.026))
            p = at(a, b)
            d = (np.abs(x - p[0]) / s) ** 0.6 + (np.abs(y - p[1]) / s) ** 0.6
            put(cv, smooth(1.15, 0.8, d) * (1 - np.clip(wood + leaf, 0, 1)), MOON_E, 0.6, 0.2)
        cv.img = L.mix(cv.img, NAVY_D, 0.0 * n)
    return f


def lay_silverband(width=0.10, ends=0.0):
    """A band of silver brocade along both edges of the crescent, a cord on its inner side, small phases of the moon woven into it."""
    def f(cv):
        x, y, w = studs(cv)
        d = np.minimum(y, w - y)
        q = noise(cv, 0.02, 5)
        k = smooth(width + 0.004, width - 0.004, d)
        put(cv, k, "#D3DCF8", 0.8, 0.6)
        cv.img = L.mix(cv.img, "#EDF2FF", 0.75 * k * np.exp(-((d - 0.018) / 0.013) ** 2))
        cv.img = L.mix(cv.img, "#97A4D2", 0.25 * k * (np.modf((x + d) / 0.022 + 90)[0] > 0.5))
        p = np.modf(x / 0.14 + 40)[0] - 0.5
        r = np.hypot(p * 0.14, d - width * 0.55)
        moon = smooth(0.026, 0.020, r) * (1 - smooth(0.022, 0.017, np.hypot(p * 0.14 - 0.013, d - width * 0.55)))
        cv.img = L.mix(cv.img, "#6D7AB0", 0.8 * moon * k)
        c = np.exp(-((d - width - 0.030) / 0.007) ** 2)
        put(cv, c * (0.65 + 0.35 * np.sign(np.sin(x * 190))), MOON, 0.5, 0.2)
        cv.mul(1 + 0.05 * q)
    return f


def lay_lining():
    """The lining: moon-grey silk with a woven pattern of crescents, it shows from behind between the horns."""
    def f(cv):
        x, y, w = studs(cv)
        n = noise(cv, 0.2, 21)
        cv.img = L.mix(np.broadcast_to(P.hexf("#8893C0"), cv.img.shape).astype(np.float32), "#5A6596", 0.7 * smooth(-0.3, 0.8, n))
        cv.img = L.mix(cv.img, "#C3CDEE", 0.5 * smooth(0.10, 0.0, np.minimum(y, w - y)))
        cv.hgt = 0.3 * n
    return f


# ---------------------------------------------------------------------------------------------------------- leather
STARS = [(-0.42, 0.62, 1.1), (-0.27, 0.74, 0.8), (-0.12, 0.66, 1.3), (0.00, 0.50, 0.8), (-0.18, 0.40, 1.0), (-0.36, 0.38, 0.7), (-0.06, 0.28, 1.1), (0.13, 0.72, 0.9),
         (0.20, 0.54, 0.7), (-0.50, 0.50, 0.7)]
LINKS = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (4, 6), (2, 7), (7, 8), (0, 9)]


def lay_starmap(front):
    """A map of the night sky in silver thread on the flap, behind the rider's calf: rings of the sky with their degrees, a stag of stars,
    a crescent in the corner."""
    def f(cv):
        cx, cy, rr = -0.10 * cv.W * front, 0.50 * cv.H, 0.42 * cv.H
        x, y = (cv.su - cx) * front, cv.sv - cy
        r, a = np.hypot(x, y), np.arctan2(y, x)
        n = noise(cv, 0.05, 31)
        k = np.maximum(0.95 * np.exp(-((r - rr) / 0.010) ** 2), 0.70 * np.exp(-((r - rr * 0.90) / 0.006) ** 2))
        tick = (np.abs(np.modf(a / (2 * math.pi) * 48 + 48)[0] - 0.5) > 0.40) & (r > rr * 0.90) & (r < rr)
        k = np.maximum(k, 0.8 * tick)
        dash = np.modf(a / (2 * math.pi) * 40 + 40)[0] < 0.6
        k = np.maximum(k, 0.55 * dash * np.exp(-((r - rr * 0.52) / 0.006) ** 2))
        k = np.maximum(k, 0.45 * (r < rr * 0.9) * np.exp(-((np.hypot(x - 0.16 * rr, y + 0.5 * rr) - rr * 0.95) / 0.006) ** 2))
        #  the stag of the sky: stars and the stitches that join them (fractions of the ring's radius)
        pts = np.array([(-0.72, -0.10), (-0.42, 0.06), (0.02, 0.05), (0.26, 0.26), (0.42, 0.44), (0.60, 0.36), (0.30, 0.62), (0.12, 0.76), (0.50, 0.70), (0.62, 0.62),
                        (-0.50, -0.34), (-0.60, -0.66), (-0.36, -0.60), (0.10, -0.32), (0.02, -0.66), (0.24, -0.62)]) * rr
        big = (0.9, 1.0, 1.0, 0.9, 1.5, 0.8, 0.8, 1.1, 0.7, 1.0, 0.8, 1.0, 0.9, 0.8, 1.0, 0.9)
        for i, j in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (4, 6), (6, 7), (4, 8), (8, 9), (1, 10), (10, 11), (10, 12), (2, 13), (13, 14), (13, 15)):
            u = pts[j] - pts[i]
            ln = np.hypot(*u)
            u = u / ln
            s, t = (x - pts[i, 0]) * u[0] + (y - pts[i, 1]) * u[1], -(x - pts[i, 0]) * u[1] + (y - pts[i, 1]) * u[0]
            k = np.maximum(k, 0.85 * (s > 0.03) & (s < ln - 0.03) & (np.modf(s / 0.034 + 50)[0] < 0.70)) * 1.0 if False else np.maximum(k, 0.85 * ((s > 0.03) & (s < ln - 0.03) & (np.modf(s / 0.034 + 50)[0] < 0.70)) * np.exp(-(t / 0.0075) ** 2))
        for (px, py), z in zip(pts, big):
            s = 0.034 * z
            k = np.maximum(k, smooth(1.15, 0.85, (np.abs(x - px) / s) ** 0.6 + (np.abs(y - py) / s) ** 0.6))
        r0 = np.random.default_rng(7)
        for _ in range(34):
            g, h = rr * 0.88 * math.sqrt(r0.uniform()), r0.uniform(0, 6.28)
            k = np.maximum(k, 0.8 * smooth(0.009, 0.005, np.hypot(x - g * math.cos(h), y - g * math.sin(h))))
        cv.img = L.mix(cv.img, "#181C38", 0.80 * smooth(rr * 1.02, rr * 0.99, r))
        put(cv, k, "#D5DDF6", 0.8, 0.35)
        cv.mul(1 + 0.04 * n)
    return f


def lay_silver_edge(at=0.055, w=0.016, col="#B9C4E8", bottom=True, top=False):
    """Two silver threads that run round a hide beside its edge."""
    def f(cv):
        d = np.full(cv.img.shape[:2], 9.0)
        for e, on in ((cv.sv, bottom), (cv.H - cv.sv, top), (cv.edge, not cv.closed)):
            if on:
                d = np.minimum(d, e)
        tw = 0.75 + 0.25 * np.sin((cv.su + cv.sv) * 230)
        put(cv, np.exp(-((d - at) / (w * 0.5)) ** 2) * tw, col, 0.7, 0.35)
        put(cv, 0.8 * np.exp(-((d - at - 2.2 * w) / (w * 0.28)) ** 2), col, 0.4, 0.15)
    return f


def lay_twigs(seed=4, step=0.42, size=0.15):
    """Sprigs of birch in silver thread, scattered over a hide."""
    def f(cv):
        r = np.random.default_rng(seed)
        k = np.zeros_like(cv.su)
        for a in np.arange(-cv.W / 2 + 0.22, cv.W / 2 - 0.15, step):
            for i, b in enumerate(np.arange(0.24, cv.H - 0.12, step)):
                px, py, t = a + r.uniform(-0.05, 0.05) + (i % 2) * step / 2, b + r.uniform(-0.05, 0.05), r.uniform(0.9, 2.2)
                x, y = (cv.su - px) * math.cos(t) + (cv.sv - py) * math.sin(t), -(cv.su - px) * math.sin(t) + (cv.sv - py) * math.cos(t)
                k = np.maximum(k, (np.abs(x) < size * 0.55) * np.exp(-(y / 0.006) ** 2))
                for g, sd in ((-0.25, 1), (-0.02, -1), (0.20, 1), (0.36, -1), (0.55, 0)):
                    u, v = x - g * size - 0.018 * abs(sd), y - sd * 0.026
                    u, v = (u + sd * v) / (1 + abs(sd) * 0.41), (v - sd * u) / (1 + abs(sd) * 0.41)
                    k = np.maximum(k, smooth(1.15, 0.8, np.abs(u) / 0.030 + (v / 0.014) ** 2))
        put(cv, k * 0.85, "#94A1CF", 0.5, 0.25)
    return f


def lay_birchbow():
    """The rear bow: a row of birches in silver on dark enamel, the full moon low between them."""
    def f(cv):
        n, q = noise(cv, 0.10, 41), noise(cv, 0.02, 42)
        cv.img = L.mix(np.broadcast_to(P.hexf("#20254A"), cv.img.shape).astype(np.float32), "#3A447E", 0.6 * smooth(0.0, 1.0, cv.V + 0.2 * n))
        y = cv.sv
        r = np.hypot(cv.su, y - 0.60 * cv.H)
        k = smooth(0.105, 0.098, r)
        cv.img = L.mix(cv.img, "#E6ECFF", k)
        cv.img = L.mix(cv.img, "#AEBBE4", 0.6 * k * smooth(0.1, 0.8, n))
        C.tag(cv, "em", 0.64 * k)
        halo = np.exp(-((r - 0.135) / 0.006) ** 2)
        g = np.random.default_rng(5)
        w = np.zeros_like(r)
        m = np.zeros_like(r)
        for x0 in np.arange(-cv.W / 2 + 0.06, cv.W / 2, 0.115):
            x0 = x0 + g.uniform(-0.03, 0.03)
            if abs(x0) < 0.10:
                continue
            t = g.uniform(0.011, 0.019)
            d = np.abs(cv.su - x0 - g.uniform(-0.08, 0.08) * (y - 0.1))
            w = np.maximum(w, smooth(t + 0.004, t - 0.002, d))
            m = np.maximum(m, (d < t) * (np.modf(y / 0.05 + g.uniform())[0] < 0.22) * (np.sin(y * 70 + x0 * 90) > -0.2))
            for _ in range(4):
                h, s = g.uniform(0.35, 0.8) * cv.H, g.choice((-1, 1))
                w = np.maximum(w, smooth(0.008, 0.004, np.abs((cv.su - x0) * s - (y - h) * 0.7)) * (y > h) * (y < h + 0.09))
        w = np.maximum(w, 0.8 * halo * (r > 0.12))
        put(cv, w, "#C3CEF0", 0.8, 0.4)
        cv.img = L.mix(cv.img, "#1A1E38", m * 0.85)
        cv.mul(1 + 0.04 * q)
    return f


def lay_knob():
    """The front knob: navy leather, a silver band with phases, a moonstone crown."""
    def f(cv):
        n = noise(cv, 0.06, 51)
        cv.img = L.mix(np.broadcast_to(P.hexf(HIDE), cv.img.shape).astype(np.float32), HIDE_L, 0.30 * smooth(0.2, 0.9, n))
        b = smooth(0.60, 0.62, cv.V) * smooth(0.83, 0.81, cv.V)
        cv.img = L.mix(cv.img, "#AEB9DC", b)
        cv.img = L.mix(cv.img, "#59648F", 0.45 * b * smooth(0.0, 0.8, n))
        for i in range(8):
            u = np.abs((cv.U - i / 8 + 0.5) % 1 - 0.5) * cv.W
            su = ((cv.U - i / 8 + 0.5) % 1 - 0.5) * cv.W
            r = np.hypot(su, (cv.V - 0.715) * cv.H)
            e = (0.0, 0.5, 1.0, 9.0, 9.0, 9.0, -1.0, -0.5)[i]
            lit = smooth(0.046, 0.040, r)
            if abs(e) < 2:
                lit = lit * (1 - smooth(0.044, 0.038, np.hypot(su - 0.05 * e, (cv.V - 0.715) * cv.H)) * (e != 0))
            cv.img = L.mix(cv.img, "#1E2348", 0.9 * lit * (u < 0.06))
            cv.hgt = 0.8 * b + smooth(0.86, 0.9, cv.V)
    return f


# ---------------------------------------------------------------------------------------------------------- moons
BEVEL, INNER = 0.12, 0.10


def front(cv):
    """Across a `plate2`: 0 the outer edge, 1 and 2 its flat face, 3 the inner edge. Both faces give the same numbers, so they carry the same drawing."""
    k = cv.U * 6
    return np.minimum(k, 6 - k), k > 3


def lay_far(col="#F4F7FF", k=0.35):
    """The face toward whoever meets the rider: it looks away from the sun of the views, so its silver is painted lighter and the lines darker."""
    def f(cv):
        far = front(cv)[1]
        lum = cv.img.mean(2)
        cv.img = L.mix(cv.img, col, k * far * smooth(0.72, 0.86, lum))
        cv.img = np.clip(cv.img * (1 - 0.35 * far * smooth(0.78, 0.60, lum))[..., None], 0, 1).astype(np.float32)
    return f


NEAR = 0.64  # how much of the emissive the face toward the rider has: the far one lies in shade in the usual light


def lay_phase(e):
    """The bright face of a moon, cut out to the shape of its phase (its inner edge is the ellipse e: -1 full, 0 half): pale moon metal, soft seas,
    three shallow craters, a smooth white limb."""
    def f(cv):
        k6, far = front(cv)
        fr = np.interp(k6, (0, 1, 2, 3), (0, BEVEL, 1 - INNER, 1))
        th = (cv.V - 0.5) * math.pi
        x, y = np.cos(th) * (1 - (1 - e) * fr), np.sin(th)
        n = noise(cv, 0.12, 61)
        c = L.mix(np.broadcast_to(P.hexf("#DCE4FA"), cv.img.shape).astype(np.float32), "#F3F6FF", 0.6 * smooth(-0.6, 0.6, n))
        for a, b, r, k in ((0.35, 0.38, 0.36, 0.8), (-0.30, 0.30, 0.30, 0.7), (0.05, -0.30, 0.34, 0.6)):  # seas
            c = L.mix(c, "#9BA8D6", 0.80 * k * smooth(1.25, 0.6, np.hypot(x - a, y - b) / r + 0.15 * n))
        h = 0.1 * n
        for a, b, r in ((0.52, -0.42, 0.15), (-0.05, 0.62, 0.11), (0.74, 0.18, 0.09)):  # craters
            d = np.hypot(x - a, y - b)
            c = L.mix(c, "#8492C6", 0.75 * smooth(r, r * 0.7, d))
            c = L.mix(c, "#FFFFFF", 0.7 * np.exp(-((d - r * 1.10) / 0.03) ** 2))
            h = h - 0.6 * smooth(r, r * 0.6, d)
        rim = np.exp(-((k6 - 1) / 0.12) ** 2) + np.exp(-((k6 - 2) / 0.14) ** 2)
        c = L.mix(c, "#6F7DB4", 0.8 * np.exp(-((k6 - 1.16) / 0.035) ** 2))
        c = L.mix(c, "#FFFFFF", 0.7 * np.clip(rim, 0, 1))
        cv.img = np.clip(L.mix(c, "#7D8ABB", 0.8 * smooth(0.85, 0.55, k6) + 0.6 * smooth(2.3, 2.6, k6)), 0, 1).astype(np.float32)
        cv.hgt = h
        C.tag(cv, "em", np.where(far, 1.0, NEAR))
    return f


def lay_sickle():
    """The big open crescents: bright silver, a chased line of light along the outer limb, a shadow line toward the horns, small stars let in."""
    def f(cv):
        n = noise(cv, 0.12, 63)
        k, far = front(cv)
        c = L.mix(np.broadcast_to(P.hexf("#D8E1FA"), cv.img.shape).astype(np.float32), "#F4F7FF", 0.6 * smooth(-0.5, 0.6, n))
        c = L.mix(c, "#AEBBE3", 0.45 * smooth(1.45, 2.0, k) * (k < 2))
        c = L.mix(c, "#6F7DB4", 0.85 * np.exp(-((k - 1.22) / 0.040) ** 2))  # the chased line
        c = L.mix(c, "#7D8ABB", 0.8 * smooth(0.85, 0.55, k) + 0.6 * smooth(2.3, 2.6, k))  # the chamfers: a darker outline, it holds the shape on a pale sky
        c = L.mix(c, "#FFFFFF", 0.9 * np.clip(np.exp(-((k - 1) / 0.12) ** 2) + np.exp(-((k - 2) / 0.12) ** 2), 0, 1))
        for i, v in enumerate(np.linspace(0.26, 0.74, 5)):
            s = (0.030, 0.042, 0.058, 0.042, 0.030)[i]
            q = (np.abs(cv.sv - v * cv.H) / s) ** 0.6 + (np.abs(k - 1.62) / (s * 5.5)) ** 0.6
            c = L.mix(c, "#7886C0", 0.8 * smooth(1.15, 0.85, q))
        cv.img = np.clip(c, 0, 1).astype(np.float32)
        cv.hgt = 0.1 * n - 0.6 * np.exp(-((k - 1.22) / 0.035) ** 2)
        C.tag(cv, "em", np.where(far, 1.0, NEAR))
    return f


def lay_coat():
    """The stag's own teal, as it is on the thigh: for the hair rags covered there."""
    def f(cv):
        cv.img = L.mix(np.broadcast_to(P.hexf(COAT), cv.img.shape).astype(np.float32), "#6FA6B0", 0.4 * smooth(-0.6, 0.8, noise(cv, 0.12, 95)))
    return f


def styles():
    st = J.base_styles()
    st["cres_cloth"] = flat(NAVY, [lay_velvet(), lay_birches(), lay_silverband()])
    st["lining"] = flat("#8893C0", [lay_lining()], density=0.45)
    for k, e in PHASES.items():
        st["ph_" + k] = flat(MOON, [lay_phase(e), lay_far()])
    st["ph_crescent"] = flat(MOON, [lay_sickle(), lay_far()])
    st["coat"] = flat(COAT, [lay_coat()], density=0.4)
    st["ring"] = silver(3, dark=0.15)
    st["silver"] = silver(3)
    st["cres"] = silver(5, dark=0.25)
    st["iron"] = silver(7, dark=0.55)
    st["leaf"] = silver(8, [lay_leaf()], dark=0.3)
    st["bell"] = silver(9, [lay_bell()], dark=0.35)
    st["buckle"] = silver(14)
    st["nail"] = silver(15, dark=0.6)
    st["gem"] = flat("#BFD0FF", [lay_moonstone()])
    st["boss"] = silver(6, [lay_bossmoon()], dens=1.6)
    st["setting"] = silver(7, [lay_setting()], dark=0.3)
    st["brow"] = flat(HIDE, [lay_browplate()], density=1.6)
    lea = lambda c, s, lay=(), rub=0.35, **kw: leather(c, s, layers=list(lay), rub=rub, rub_col=HIDE_L, stitch=False, **kw)  # noqa: E731
    grain = dict(col=HIDE_L)
    st["strap"] = lea(HIDE_D, 4, [L.lay_stitches((0.02,), ends=False, col=THREAD, seed=9)])
    st["rein"] = lea("#2E3358", 5, [lay_reinstuds()])
    st["belt"] = lea("#30355C", 5, [lay_light_rim(0.04, HIDE_L), L.lay_stitches((0.030,), ends=False, col=THREAD, seed=3), lay_phaserow()])
    st["collar"] = lea("#30355C", 52, [lay_grain(0.042, 2, **grain), lay_silver_edge(0.055, 0.020, top=True), lay_collarmoons()])
    st["apron"] = lea(HIDE, 53, [lay_grain(seed=3, **grain), lay_twigs(), lay_silver_edge(0.08, 0.016, top=False)])
    for sd in (-1, 1):
        st["flap%d" % sd] = lea("#333A66", 3, [lay_grain(seed=4, **grain), lay_starmap(-sd), lay_panel(-sd, box=(0.215, 0.425, 0.13, 0.76), col="#1E2140", rub="#5F6A98"), C.lay_tint("#AFBBE2"), lay_silver_edge(0.055, 0.020)], 0.25)
    st["seat"] = lea("#262A4A", 1, [lay_pads()])
    st["padded"] = lea("#262A4A", 2, [lay_quilt()])
    st["seatrim"] = leather(HIDE_D, 6, layers=[lay_seat_rim("#8C98C8")], stitch=False, rub=0.0)
    st["girth"] = lea("#23264A", 14, [J.B.lay_band(), C.lay_tint("#8C98C8")], 0.25)
    st["stirrupstrap"] = lea("#3A416E", 15, [L.lay_stitches((0.026,), ends=False, col=THREAD, seed=8), J.B.lay_holes()], 0.45)
    st["fender"] = lea("#30355C", 16, [lay_silver_edge(0.05, 0.016, top=False)])
    st["bowrim"] = silver(9, dark=0.3)
    st["cantle"] = flat(NAVY, [lay_birchbow()], density=1.5)
    st["pommel"] = flat(HIDE, [lay_knob()])
    st["stirrup"] = dict(silver(12), layers=[C.lay_silver(12, 0.8), lambda cv: cv.mul(np.full_like(cv.V, 0.72))])
    st["tread"] = dict(silver(13), layers=[C.lay_silver(13, 1.0), lambda cv: cv.mul(np.full_like(cv.V, 0.45))])
    return st


def lay_leaf():
    """A birch leaf beaten from silver: a midrib, slanted veins, a toothed dark edge."""
    def f(cv):
        x, y = np.abs(cv.U - 0.5) * 2, cv.V
        v = np.abs(np.modf(y * 7 - x * 1.6 + 5)[0] - 0.5) * 2
        cv.img = L.mix(cv.img, "#59638C", 0.75 * smooth(0.35, 0.05, v) * smooth(0.05, 0.12, x))
        cv.img = L.mix(cv.img, "#F2F5FF", smooth(0.10, 0.04, x))
        cv.img = L.mix(cv.img, "#4A5480", 0.6 * smooth(0.86, 1.0, x))
        cv.hgt = cv.hgt + 0.9 * smooth(0.12, 0.03, x) - 0.6 * smooth(0.35, 0.05, v)
    return f


def lay_bell():
    def f(cv):
        cv.img = L.mix(cv.img, "#2A3052", 0.85 * (np.abs(cv.V - 0.22) < 0.05))
        cv.img = L.mix(cv.img, "#FFFFFF", 0.6 * np.exp(-((cv.V - 0.55) / 0.09) ** 2))
    return f


def lay_moonstone():
    """A moonstone: milky, a cool blue sheen that lies across it, a pale heart."""
    def f(cv):
        n = noise(cv, 0.05, 71)
        t = cv.V + 0.12 * np.sin(cv.U * 2 * math.pi) + 0.08 * n
        cv.img = L.mix(np.broadcast_to(P.hexf("#AFC2F4"), cv.img.shape).astype(np.float32), "#7C97E6", 0.7 * smooth(0.55, 0.15, t))
        cv.img = L.mix(cv.img, "#FBFDFF", 0.9 * np.exp(-((t - 0.62) / 0.16) ** 2))
        C.tag(cv, "em", 0.36 + 0 * cv.U)
    return f


def lay_bossmoon():
    """The disc on the croup: the full moon in a ring of its eight phases."""
    def f(cv):
        x, y = cv.su, cv.sv - cv.H / 2
        R = cv.W / 2
        r, a = np.hypot(x, y), np.arctan2(y, x)
        n = noise(cv, 0.07, 81)
        cv.img = L.mix(cv.img, "#20254A", 0.92 * smooth(R * 0.55, R * 0.58, r) * smooth(R * 0.94, R * 0.91, r))
        k = smooth(R * 0.50, R * 0.47, r)
        cv.img = L.mix(cv.img, "#E4EAFD", k)
        for p, q, s in ((0.15, 0.12, 0.15), (-0.18, 0.05, 0.12), (0.02, -0.20, 0.12)):
            cv.img = L.mix(cv.img, "#9DABD6", 0.8 * k * smooth(1.2, 0.8, np.hypot(x / R - p, y / R - q) / s + 0.2 * n))
        C.tag(cv, "em", 0.45 * k)
        for i in range(8):
            t = i * math.pi / 4 + math.pi / 2
            u, v = x - math.cos(t) * R * 0.745, y - math.sin(t) * R * 0.745
            d, e = np.hypot(u, v), (-1.0, -0.4, 0.0, 0.55, 1.3, 0.55, 0.0, -0.4)[i]
            s = R * 0.125
            side = 1 if i < 4 else -1
            on = (d < s) * (u * side > e * np.sqrt(np.clip(s * s - v * v, 0, None))) if e < 1 else 0 * d
            cv.img = L.mix(cv.img, "#DCE4FB", on * 1.0)
            cv.img = L.mix(cv.img, "#8E9BC8", np.exp(-((d - s) / 0.005) ** 2))
        cv.mul(1 + 0 * a)
    return f


def lay_setting():
    """The plate behind the moonstone: a silver wall and rim, dark enamel within."""
    def f(cv):
        cv.img = L.mix(cv.img, "#1E2348", 0.9 * smooth(0.90, 0.94, cv.V))
    return f


def lay_phaserow(pitch=0.17, r=0.042):
    """Silver studs along a strap, each a phase of the moon."""
    def f(cv):
        n = max(1, int(cv.H / pitch))
        for i in range(n):
            y = cv.sv - (i + 0.5) * cv.H / n
            d = np.hypot(cv.su, y)
            e = (0, 0.55, -0.4)[i % 3]
            lit = smooth(r, r - 0.005, d) * (cv.su > e * np.sqrt(np.clip(r * r - y * y, 0, None)) if i % 3 != 0 else 1)
            put(cv, lit, "#D5DDF6", 0.9, 0.5)
    return f


def lay_collarmoons():
    """Crescents and stars in silver along the middle of the breast collar."""
    def f(cv):
        k = np.zeros_like(cv.su)
        y = cv.sv - cv.H * 0.5
        for i, x0 in enumerate(np.arange(0.16, cv.W / 2, 0.21)):
            for s in (-1, 1):
                x = (cv.su - s * x0) * s
                if i % 2:
                    k = np.maximum(k, smooth(1.15, 0.85, (np.abs(x) / 0.045) ** 0.6 + (np.abs(y) / 0.045) ** 0.6))
                else:
                    d = np.hypot(x, y)
                    k = np.maximum(k, smooth(0.054, 0.048, d) * (1 - smooth(0.048, 0.042, np.hypot(x - 0.024, y))))
        put(cv, k, "#C9D3F2", 0.8, 0.45)
    return f


def lay_reinstuds(step=0.15):
    def f(cv):
        y = (np.modf(cv.sv / step + 0.5)[0] - 0.5) * step
        for u in (0.125, 0.625):
            d = np.hypot((cv.U - u) * cv.W, y)
            put(cv, smooth(0.020, 0.015, d), "#D5DDF6", 0.9, 0.4)
    return f


def lay_browplate():
    """The plate on the brow: navy leather in a silver frame, a sprig of birch up its middle."""
    def f(cv):
        n = noise(cv, 0.05, 91)
        cv.img = L.mix(np.broadcast_to(P.hexf("#30355C"), cv.img.shape).astype(np.float32), HIDE_L, 0.3 * smooth(0.2, 0.9, n))
        d = np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge)
        put(cv, smooth(0.052, 0.046, d), "#B7C2E4", 0.9, 0.6)
        cv.img = L.mix(cv.img, "#F2F5FF", smooth(0.03, 0.02, d) * 0.7)
        k = np.exp(-(cv.su / 0.007) ** 2) * (cv.V > 0.15) * (cv.V < 0.85)
        for i, v in enumerate(np.linspace(0.22, 0.80, 7)):
            for s in (-1, 1):
                x, y = cv.su * s - 0.045, cv.sv - v * cv.H - 0.03
                k = np.maximum(k, smooth(1.15, 0.8, np.abs(x + y) / 0.050 + ((y - x) / 0.022) ** 2))
        put(cv, k, "#C9D3F2", 0.7, 0.4)
    return f


PHASES = dict(half=0.0, full=-1.0)


# ---------------------------------------------------------------------------------------------------------- the set
class MoonStag(J.StagSet):
    blade, crescent, gem, knob = C.ShadowWarg.blade, C.ShadowWarg.crescent, C.ShadowWarg.gem, C.ShadowWarg.knob

    CARRIED = ("Liscie", "Piers")

    def __init__(self, variant):
        super().__init__()
        self.variant = variant

    # ------------------------------------------------------------------------------------------------ chains and moons
    def link3(self, name, p, d, n, bind, part, a=0.105, b=0.062, wire=0.024, m=6):
        """A light link: an oval of three-sided wire, 36 triangles."""
        d, n = unit(d), unit(n - unit(d) * (n @ unit(d)))
        x = np.cross(d, n)
        rows = []
        for t in np.linspace(0, 2 * math.pi, m + 1) + math.pi / m:
            c, s = math.cos(t), math.sin(t)
            o = unit(d * c * b + x * s * a)
            q = p + d * a * c + x * b * s
            rows.append([q + o * math.cos(g) * wire + n * math.sin(g) * wire for g in (0, 2.094, 4.189)])
        g = self.st.grid(name, np.array(rows), "moon", "iron", bind, part, closed=True, uv="norm", inside=p, share="link3", dens=1.6)
        g.tube_path = [L.vec(np.mean(r, 0)) for r in rows]
        g.soft = True

    def chain(self, name, path, bind, part="Lancuchy", up=V(0, 1, 0), pitch=0.165):
        """Real links along a path, every other one turned."""
        path = spline(path, 60)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        n = max(1, int(round(s[-1] / pitch)))
        for i in range(n):
            u = (i + 0.5) * s[-1] / n
            at = lambda q: np.array([np.interp(q, s, path[:, k]) for k in range(3)])  # noqa: E731
            d = unit(at(u + 0.05) - at(u - 0.05))
            side = unit(np.cross(d, up if abs(d @ up) < 0.9 else V(0, 0, 1)))
            self.link3(f"link{name}{i}", at(u), d, side if i % 2 else np.cross(side, d), bind, part)

    def plate2(self, name, a, b, n, thick, style, bind, part, dens, bevel, inner):
        """A sickle between its edges a (outer) and b (inner) with two equal flat faces, both chamfered all round (`blade` has a ridge for a back)."""
        t = n * np.broadcast_to(thick, len(a))[:, None]
        w = b - a
        rows = np.stack([a, a + w * bevel + t, b - w * inner + t, b, b - w * inner - t, a + w * bevel - t], 1)
        p = self.st.grid(name, rows, "moon", style, bind, part, closed=True, uv="norm", share=style, dens=dens)
        p.tube_path = [L.vec(q) for q in (a + b) / 2]

    def moon(self, name, c, R, kind, side, bind, n=V(0, 0.14, 1), part="Fazy"):
        """One phase: a bright plate of real thickness, both faces painted, in the shape of what is lit; the rest of the moon is open air in a thin
        ring. `side` = where its lit limb is (+ = +X). It hangs from the top of its ring at c + up * R."""
        n = unit(n)
        up = unit(V(0, 1, 0) - n * n[1])
        x = unit(np.cross(up, n)) * 1.0
        x = x * np.sign(x[0]) * side
        m = 13
        th = np.linspace(-math.pi / 2, math.pi / 2, m)
        a = c + (x * (np.cos(th) * R)[:, None]) + up * (np.sin(th) * R)[:, None]
        b = c + (x * (np.cos(th) * R * PHASES[kind])[:, None]) + up * (np.sin(th) * R)[:, None]
        f = np.abs(np.linspace(-1, 1, m))
        self.plate2(name, a, b, n, 0.045 * np.interp(f, (0, 0.7, 1), (1, 0.8, 0.15)), "ph_" + kind, bind, part, 1.25, BEVEL, INNER)
        t = np.linspace(0, 2 * math.pi, 23)[:-1]
        self.st.tube(name + "ring", [c + (x * math.cos(g) + up * math.sin(g)) * (R + 0.010) for g in t], 0.026, "moon", "ring", bind, part, sides=4, closed_path=True, share="mring%d" % round(R * 100), dens=0.9)
        self.st.pieces[-1].soft = True

    def sickle_moon(self, name, c, R, o, n, bind, part="Fazy", m=21, spread=132):
        """An open crescent, its belly toward `o`, the face toward `n`: one smooth blade of silver, thick in the middle, two sharp horns."""
        n = unit(n)
        o = unit(o - n * (o @ n))
        x = np.cross(n, o)
        th = np.radians(np.linspace(-spread, spread, m))
        f = np.abs(np.linspace(-1, 1, m))
        w = R * 0.62 * (1 - f ** 2.0) + 0.006
        ring = lambda k: c + o * (np.cos(th) * k)[:, None] + x * (np.sin(th) * k)[:, None]  # noqa: E731
        self.plate2(name, ring(np.full(m, R)), ring(R - w), n, 0.065 * np.interp(f, (0, 0.8, 1), (1, 0.7, 0.15)), "ph_crescent", bind, part, 1.35, 0.14, 0.12)

    def tine(self, sd, y, z, x0=0.6, h=0.10):
        """The middle and the radius of an antler's tine at a height, near z."""
        p = self.st.m.pos
        on = self.antlers & (np.abs(p[:, 1] - y) < h) & (np.abs(p[:, 2] - z) < 0.22) & ((p[:, 0] - CX) * sd > x0)
        q = p[on]
        c = (q.min(0) + q.max(0)) / 2
        return V(c[0], y, c[2]), float(np.median(np.hypot(q[:, 0] - c[0], q[:, 2] - c[2])))

    def wrap(self, name, c, d, r, bind, part="Lancuchy", w=0.055):
        """A silver band round a tine."""
        d = unit(d)
        x = unit(np.cross(d, V(0, 0.1, 1)))
        y = np.cross(d, x)
        g = np.linspace(0, 2 * math.pi, 9)[:-1]
        rows = np.array([[c + d * e + (x * math.cos(t) + y * math.sin(t)) * k for t in g] for e, k in ((-w * 1.3, r), (-w, r + 0.035), (w, r + 0.035), (w * 1.3, r))])
        q = self.st.grid(name, rows, "moon", "silver", bind, part, closed=True, uv="norm", share="wrap", dens=1.5)
        q.tube_path = [L.vec(c + d * e) for e in (-w, -w / 2, w / 2, w)]

    def moons(self):
        b = self.b_antler
        tops = {}
        for sd in (-1, 1):
            c, r = self.tine(sd, 6.52, -1.42)
            tops[sd] = c
            self.wrap(f"wraptop{sd}", c, V(0, 1, 0), max(r, 0.05) + 0.02, b)
        A, B_ = tops[-1], tops[1]
        mid = (A + B_) / 2
        sag = 0.62
        way = lambda u: V(mid[0] + u * (B_[0] - A[0]) / 2, A[1] - 0.06 - sag * (1 - abs(u) ** 2.0), mid[2] - 0.16 * (1 - u * u))  # noqa: E731
        self.chain("arc", [way(u) for u in np.linspace(-0.97, 0.97, 15)], b, pitch=0.195)
        if self.variant == "v1a":
            for i, (u, R, k) in enumerate(((0.0, 0.25, "full"), (0.30, 0.20, "half"), (0.55, 0.18, "half"), (0.79, 0.16, "crescent"))):
                for sd in (-1, 1) if u else (1,):
                    p = way(u * sd)
                    self.moon(f"moon{i}{sd}", p - V(0, R + 0.075, -0.02), R, k, -sd, b)
            return
        #  the small full moon in the middle is for whoever meets the rider: from behind his head hides it
        for i, (u, R, k) in enumerate(((0.0, 0.27, "full"), (0.62, 0.35, "half"))):
            for sd in (-1, 1) if u else (1,):
                p = way(u * sd)
                self.moon(f"moon{i}{sd}", p - V(0, R + 0.075, -0.02 - 0.05 * bool(u)), R, k, sd, b)
        for sd in (-1, 1):  # the crescents: on a drop from the outer beam of each antler, past the shoulders of a caped rider
            c, r = self.tine(sd, 5.93, -1.86, 1.3)
            self.wrap(f"wrapout{sd}", c, V(0, 1, 0), max(r, 0.05) + 0.02, b)
            p = c + V(sd * (r + 0.05), -0.04, r + 0.12)
            R = self.SICKLE
            n = unit(V(sd * 0.12, 0.14, 1))
            o = unit(V(sd * 0.94, -0.34, 0) - n * (V(sd * 0.94, -0.34, 0) @ n))
            x = np.cross(n, o)
            hook = min((o * math.cos(t) + x * math.sin(t) for t in np.radians((-104, 104))), key=lambda e: -e[1]) * R * 0.93  # the middle of the upper horn
            q = p + V(0, -0.30, 0) - hook
            self.chain(f"drop{sd}", [p, p + V(0, -0.15, 0), p + V(0, -0.30, 0)], b)
            self.sickle_moon(f"moonc{sd}", q, R, o, n, b)
            t = tops[sd]  # a slack chain from the top tine to the outer one
            swag = lambda u, a=t, e=c, sd=sd, r=r: a + (e - a) * u + V(sd * (0.05 + 0.34 * u * (1 - u) + (r + 0.03) * u), -0.05 - 0.62 * u * (1 - u), 0.10)  # noqa: E731
            self.chain(f"swag{sd}", [swag(u) for u in np.linspace(0.03, 0.97, 11)], b, pitch=0.205)

    SICKLE = 0.66

    # ------------------------------------------------------------------------------------------------ croup
    #  s: angle down from the spine (upper part) or height (lower part), z of the front and the rear edge
    HORN = ((0.00, 0, 0.80, 1.62), (0.12, 20, 0.74, 1.68), (0.24, 41, 0.68, 1.78), (0.36, 60, 0.68, 1.88), (0.48, 78, 0.74, 1.95), (0.60, 2.50, 0.88, 2.00), (0.72, 2.17, 1.12, 2.05),
            (0.83, 1.88, 1.46, 2.12), (0.93, 1.62, 1.88, 2.22), (1.00, 1.38, 2.30, 2.32))

    def flank(self, y, z, sd):
        """The rump's |x| at a height, seen from the side."""
        a = np.linspace(20, 165, 70)
        g = self.rp(np.full(70, z), a * sd)[0]
        return np.interp(-y, -np.minimum.accumulate(g[:, 1]), (g[:, 0] - CX) * sd)

    def horn(self, sd, off):
        """One half of the crescent as points [q across, s along]."""
        q = np.linspace(0, 1, 7)
        cols = []
        for s, a, z0, z1 in self.HORN:
            z = z0 + (z1 - z0) * q
            if a >= 3 or s == 0:
                #  close on the back (the capes), only its front edge rises to the rear bow
                lift = np.interp(a, (0, 40, 70), (0.014, 0.020, 0.050)) + 0.05 * smooth(0.4, 0, q) * smooth(25, 60, a) + 0.085 * smooth(0.22, 0, q) * smooth(60, 40, a)
                p = self.rp(z, a * sd, lift + off)[0]
                stand = smooth(50, 80, a) * 0.05 * (1 - q)
                p[:, 0] += sd * stand
            else:
                body = np.array([self.flank(max(a, 2.05), c, sd) for c in z]) + 0.075
                k = smooth(2.75, 1.46, a)  # it leaves the thigh: the front edge most, so its face turns to whoever rides behind
                x = np.maximum(body, 0.92 + (0.76 - 0.17 - 0.34 * min(1, (z1 - z0) / 0.6) * (q - 0.5)) * k)
                y = a + 0.05 * (q - 0.5)
                p = np.stack([CX + sd * (x + off), np.broadcast_to(y, x.shape), z], -1)
            cols.append(p)
        P0 = np.stack(cols, 1)
        P0[:, 5:-1] = (P0[:, 4:-2] + 2 * P0[:, 5:-1] + P0[:, 6:]) / 4
        from scipy.interpolate import PchipInterpolator
        return PchipInterpolator(np.arange(P0.shape[1]), P0, axis=1)(np.arange(2 * P0.shape[1] - 1) / 2)

    def cloth(self):
        st = self.st
        w = {}
        for sd in (-1, 1):
            P0 = self.horn(sd, 0.0)
            mid = P0[3]
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))])
            w[sd] = np.linalg.norm(np.diff(P0, axis=0), axis=2).sum(0)
            CUT.update(s=np.linspace(0, 1, len(mid)), wide=w[sd], long=float(s[-1]))
            surf = self.b_croup
            low = L.surface_bind(st, self.croup_skin & (st.m.pos[:, 1] > 2.7) & (np.abs(st.m.pos[:, 0] - CX) > 0.4), 60)

            def bind(pos, surf=surf, low=low):
                k = smooth(3.2, 2.7, pos[:, 1])[:, None]
                q = pos.copy()
                q[:, 1] = np.maximum(q[:, 1], 2.95)
                return surf(pos) * (1 - k) + low(q) * k
            bind.keep = self.croup_skin
            c = P0.reshape(-1, 3).mean(0)
            N = L.grid_normals(P0, V(sd, 0.5, 0.2))
            p = st.grid(f"cloth{sd}", P0, "velvetn", "cres_cloth", bind, "Kapa", uv="norm", inside=V(CX, 2.6, 1.0), share="cres_cloth", dens=1.9)
            e = np.ones(P0.shape[:2])
            e[0] = e[-1] = e[:, -1] = 0
            P1 = P0 - N * (0.016 + 0.024 * e)[..., None]  # (never in the same plane: the quads are not flat)
            q = st.grid(f"clothin{sd}", P1, "velvetn", "lining", bind, "Kapa", uv="norm", inside=c + V(sd * 5, 2, 0), share="lining", dens=0.5)
            q.turned = np.ones(P0.shape[0] * P0.shape[1], bool)
            p.two_sided = q.two_sided = False
            self.edge = getattr(self, "edge", {})
            self.edge[sd] = (P0, N, bind)
            # bells along the rear edge
            for i, (j, r) in enumerate(((4, 0.050), (5, 0.056), (6, 0.050), (7, 0.056), (8, 0.050))):
                at = P0[6, 2 * j] + V(0, -0.015, 0.015)
                self.bell(f"bell{sd}{i}", at, V(0, -1, 0.10), r, bind, "Dzwonki")
            self.gem(f"tip{sd}", P0[3, -1] + V(0, 0.02, 0), V(0, -1, 0.1), 0.050, 0.22, bind, "Dzwonki")
        # the strap down the spine: it holds both halves and hides their seam
        z = np.linspace(0.86, 1.68, 7)
        rows, nn = self.rp(z[:, None], np.array([-9, -4.5, 4.5, 9])[None], np.interp(z, (0.86, 1.0), (0.095, 0.034))[:, None])
        st.plate("crupper", rows, "night", "belt", self.b_croup, "Kapa", nn, thick=0.03, dens=1.4)
        #  behind the hem of Straznik Lasu (he dips into the bare croup down to z 1.3), before the one of Wladca Nocy (z 1.7)
        p, n = self.rp(1.49, 0.0, 0.036)
        self.disc("bossmoon", p, n, 0.175, "boss", self.b_cage, "Kapa", up=V(0, 0, -1), dome=0.012, th=0.012, dens=2.0)
        st.pieces[-1].slot = "moon"

    # ------------------------------------------------------------------------------------------------ front
    def breast(self):
        """A moonstone in a silver crescent over the old ring, bells along the lower edge, birch leaves of silver over the shoulders."""
        b = self.rigid(self.yk(0.15, 180)[0], self.yoke_skin, 16)
        #  all of it sits in a plate that lies on the leather (its crown there: y 2.9, z -2.70), nothing hangs in front of it
        n = unit(V(0, -0.20, -1))
        up = unit(V(0, 1, 0) - n * n[1])
        x = np.cross(up, n)
        p = V(CX, 2.905, -2.712)
        g = np.linspace(0, 2 * math.pi, 13)[:-1]
        ring = lambda r, h: [p + (x * math.cos(t) + up * math.sin(t)) * r + n * h for t in g]  # noqa: E731
        self.st.grid("cresplate", np.array([ring(0.245, -0.10), ring(0.245, 0.004), ring(0.225, 0.022)]), "night", "setting", b, "Piers", closed=True, uv="norm", inside=p - n * 0.05,
                     caps=(None, p + n * 0.022), dens=1.6)
        self.crescent("cres", p + n * 0.034, up, n, 0.200, b, "Piers", thick=0.045, m=13)
        self.gem("cresgem", p + up * 0.150 + n * 0.040, -up, 0.080, 0.24, b, "Piers", share="biggem")
        for sd in (-1, 1):
            for i, f in enumerate((158, 143, 128, 114)):
                q, nn = self.yk(np.interp(f, (114, 125, 150, 180), (-0.30, -0.27, -0.13, -0.07)), f * sd, 0.055)
                at = L.surface_bind(self.st, self.yoke_skin, 30)
                self.bell(f"bbell{sd}{i}", q, V(0, -1, 0), (0.055, 0.050, 0.055, 0.050)[i], at, "Dzwonki")
            #  a sprig of birch along the collar: leaves to both sides of it, every point laid over the leather itself
            r = np.linalg.norm(self.yk(0.0, 80 * sd)[0] - self.YOKE[0])
            deg = 57.3 / r
            for i, (f0, up, ln) in enumerate(((60, 1, 0.32), (66, -1, 0.34), (75, 1, 0.36), (81, -1, 0.36), (90, 1, 0.33), (95, -1, 0.31), (103, 0, 0.32))):
                a = math.radians(38) * up
                s0 = -0.02 - 0.05 * math.sin((f0 - 56) / 48 * 3.1)
                rows = []
                for t, k, lift in ((0, 0.10, 0.0), (0.28, 0.92, 0.030), (0.62, 0.78, 0.034), (1.0, 0.0, 0.008)):
                    rows.append([self.yk(s0 + ln * t * math.sin(a) + ln * 0.27 * k * e * math.cos(a), (f0 + deg * (ln * t * math.cos(a) - ln * 0.27 * k * e * math.sin(a))) * sd,
                                         0.074 + 0.034 * (i % 2) + lift + (0.028 if e == 0 and k > 0.2 else 0))[0] for e in (-1, 0, 1)])
                self.leaf(f"leaf{sd}{i}", np.array(rows), self.b_yoke, "Liscie")

    def leaf(self, name, rows, bind, part):
        """A silver leaf from its points [stalk .. tip, 3 across]: one face with a fold, 12 triangles (it lies on the collar: nobody sees its back)."""
        N = L.grid_normals(rows, rows.reshape(-1, 3).mean(0) - self.YOKE[0])
        c, n = rows.reshape(-1, 3).mean(0), unit(N.reshape(-1, 3).mean(0))
        self.st.grid(name, rows, "moon", "leaf", bind, part, uv="norm", inside=c - n * 4, share="leaf", dens=1.8)

    def brow(self):
        """A leather plate up the face to a crescent between the antlers."""
        s = np.array([0.02, 0.18, 0.40, 0.62, 0.84, 1.0])
        w = np.array([6, 22, 30, 36, 32, 14.0])
        g = np.linspace(-1, 1, 7)
        P0, N = self.fc(s[:, None], w[:, None] * g[None], 0.030)
        self.st.plate("brow", P0, "night", "brow", self.b_head, "Czolo", N, thick=0.04, dens=1.6)
        p, n = self.fc(0.88, 0.0, 0.05)
        up = unit(V(0, 1, 0.10))
        self.crescent("browc", p + up * 0.30 + V(0, 0, -0.06), up, V(0, 0.2, -1), 0.30, self.b_head, "Czolo", spread=122, thick=0.05, m=13)
        self.gem("browgem", p + n * 0.03 + up * 0.13, V(0, -1, -0.35), 0.070, 0.22, self.b_head, "Czolo", share="biggem")

    def bridle(self):
        """The animal's brown head straps in the set's own leather: a skin of their very shape."""
        p = self.st.m.pos
        on = self.brown & (p[:, 1] > 4.2) & (p[:, 2] < -2.05) & (p[:, 2] > -3.0) & ~self.antlers
        F = self.st.m.faces
        keep = np.zeros(len(p), bool)
        keep[np.unique(F[on[F].sum(1) >= 2])] = True
        P0, F, b = self.skin_of(on & keep, 0.012)
        self.st.solid("bridle", P0, F, "night", "strap", b, "Czolo", dens=0.5)

    def reins(self):
        """From the old bit over the mane to the knob of the saddle, a slack bow; each point between head and saddle."""
        for sd in (-1, 1):
            path = spline([V(CX + sd * 0.27, 4.36, -2.74), V(CX + sd * 0.50, 4.22, -2.52), V(CX + sd * 0.74, 4.02, -2.12), V(CX + sd * 0.74, 3.98, -1.80), V(CX + sd * 0.62, 4.10, -1.45), V(CX + sd * 0.48, 4.28, -1.16), V(CX + sd * 0.30, 4.40, -0.98)], 15)
            s = np.linspace(0, 1, 15)

            def bind(pos, path=path, s=s):
                k = s[np.argmin(((pos[:, None] - path[None]) ** 2).sum(2), 1)][:, None]
                k = smooth(0.05, 0.85, k)
                return self.b_head(pos) * (1 - k) + self.b_saddle(pos) * k
            bind.keep = self.croup_top
            self.st.tube(f"rein{sd}", path, 0.034, "night", "rein", bind, "Wodze", sides=4, share="rein", dens=1.0)
        path = [V(CX + 0.36 * math.cos(t), 4.27, -0.99 + 0.17 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 11)[:-1]]

    def fitted(self, baked, frames):
        """What lies on the collar goes with the collar: leaves bend with the leather (each point has the finished weights of the leather under it and
        keeps its height over it), the breast moon and the bells move whole."""
        names = [p.name for p in self.st.pieces]
        col = np.nonzero(baked.piece == names.index("collar"))[0]
        lift = baked.rest[col] - self.start[col]
        for i, nm in enumerate(names):
            own = np.nonzero(baked.piece == i)[0]
            whole = nm.startswith(("bbell", "cres"))
            if not whole and not nm.startswith("leaf"):
                continue
            at = np.repeat(baked.rest[own].mean(0)[None], len(own), 0) if whole else baked.rest[own]
            if nm.startswith("cres"):  # plate, crescent and stone move as one
                at = np.repeat(V(CX, 2.88, -2.71)[None], len(own), 0)
            d = np.linalg.norm(at[:, None] - baked.rest[col][None], axis=2)
            near = np.argsort(d, 1)[:, :6]
            k = 1 / np.maximum(np.take_along_axis(d, near, 1), 0.02) ** 2
            k = (k / k.sum(1, keepdims=True))[..., None]
            w = (baked.W[col][near] * k).sum(1)
            np.put_along_axis(w, np.argsort(-w, 1)[:, 4:], 0, 1)
            baked.W[own] = w / w.sum(1, keepdims=True)
            baked.rest[own] += (lift[near] * k).sum(1)
        L.set_points(baked.ob, baked.rest)

    def finish(self, paths):
        """Moons, stones and the small moon on the rear bow: no mirror, a faint emissive map (`_emisja.png`, 0.70 at most, on the far faces)."""
        from PIL import Image
        em = np.zeros((L.ATLAS, L.ATLAS), np.float32)
        sty, done = styles(), set()
        for k, p in enumerate(self.st.pieces):
            if p.kind != "grid" or p.rect in done or not p.style.startswith(("ph_", "gem", "boss", "cantle")):
                continue
            done.add(p.rect)
            x, y, w, h = [int(q) for q in p.rect]
            cv = P.Canvas(w, h, p.W, p.H, row_v=p.row_v if p.uvmode == "trap" else None, row_len=p.row_len if p.uvmode == "trap" else None, closed=p.closed, seed=k * 7 + 1)
            P.paint_piece(cv, sty[p.style], p.fold, p.row_v)
            if "em" in cv.__dict__:
                em[y:y + h, x:x + w] = cv.__dict__["em"]
        mr = np.asarray(Image.open(paths[2]).convert("RGB"), np.float32) / 255
        k = np.clip(em * 2.0, 0, 1)[..., None]
        mr = mr * (1 - k) + np.array([0, 0.55, 0.05]) * k
        Image.fromarray((np.clip(mr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(paths[2])
        Image.fromarray((em * 0.70 * 255 + 0.5).astype(np.uint8), "L").save(paths[0].replace("_atlas", "_emisja"))

    def signature(self):
        self.cloth()
        self.moons()
        self.breast()
        self.brow()
        self.bridle()
        self.reins()

    def build(self):
        st = super().build()
        for p in st.pieces:
            if p.style in ("bowrim", "stirrup", "tread", "nail", "bell"):
                p.slot = "moon"
            elif p.style in ("cantle", "pommel"):
                p.slot = "night"
            elif p.slot == "hide":
                p.slot = "night"
        return st


for _s, _p in (("velvetn", (0.84, 0.0, 0.0, 0.0)), ("coat", (0.80, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p

NOT_WORN = ("Lancuchy", "Fazy", "Dzwonki", "Strzemiona", "Czolo", "Wodze")  # (leaves and breast moon are measured, `fitted` places them)
CLOSE = [("fazy ksiezyca na porozu", 170, 18, (0.14, 5.9, -1.5), 4.6), ("kapa wycieta w sierp", 140, 22, (0.3, 2.9, 1.4), 3.6), ("mapa nieba na tybince", 90, 6, (1.0, 3.1, 0.0), 2.2),
         ("brzozy na rogu kapy", 100, 8, (1.0, 2.6, 1.5), 2.2), ("kamien ksiezycowy na piersi", 8, 4, (0.14, 3.0, -2.4), 2.2), ("czolo", 28, 14, (0.14, 5.0, -2.8), 2.2),
         ("tylny lek z brzozami", 178, 34, (0.14, 4.0, 1.0), 2.2), ("liscie brzozy na barku", 70, 8, (0.9, 3.3, -1.7), 2.2)]

if __name__ == "__main__":
    J.run(MoonStag, styles, "gear_mountskin_stag_moon", "Ksiezycowy Jelen", "art/mounts/gear/gear_mountskin_stag_moon.glb", "v4", close=CLOSE, not_worn=NOT_WORN,
          hangs=("Lancuchy", "Fazy", "Wodze"), beside="przy sierpie")
