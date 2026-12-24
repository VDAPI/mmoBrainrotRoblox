"""The embroidery of "Gwiezdna suknia" (postac.gwiezdna_suknia): stars sewn by hand on dark cloth, few at the waist, a drift
of them at the hem. Nothing repeats: sizes follow a power law, the crowd follows a cloudy field, every star has its own
points, turn, thread and wear. Layers for the painter (uczen_akademii_paint.Canvas)."""

import math
import random

import numpy as np
from PIL import Image, ImageDraw

from gwiezdna_suknia_kit import mix, noise
from uczen_akademii import K, P

CREAM, GOLD, GOLD_D, LILAC, PALE = "#D8CBA6", "#B4935A", "#5B4526", "#9C96BE", "#E4DCC6"


def rgb(col, k=1.0):
    return tuple(int(max(0, min(255, q * 255 * k))) for q in P.hexf(col))


def cloud(cv, seed, cells=(0.95, 0.42, 0.17)):
    """A drifting field 0..1: big patches with smaller ones in them."""
    n = sum(w * noise(cv, c, seed + i) for i, (c, w) in enumerate(zip(cells, (0.55, 0.32, 0.18))))
    return np.clip(0.5 + 0.62 * n, 0, 1)


SEWN = {}  # piece name -> the Piece: the painter's way to the cloth's true shape


POSED = {}  # piece name -> its points in the moving poses (R x C x 3 each)


def widen(p, k):
    """Lays a flaring cloth out as (almost) a rectangle: k = 1 stretches every row to the longest one. Laid out at its true
    width the train's columns lean over by 60 degrees at the sides, and a star there is sheared by every bend of the cloth;
    in a rectangle the columns stand upright, only the scale differs, and that the painter undoes (Drape)."""
    p.wide = []
    for j, n in enumerate(p.row_len):
        q = 1 + k * (p.W / n - 1)
        p.wide.append(q)
        p.row_cum[j] = [c * q for c in p.row_cum[j]]
        p.row_len[j] = n * q


def star_shapes(p):
    """[(place across the hem -1..1, V, size, elongation at rest, in the run)] of the stars painted on the cloth."""
    dr = Drape(p)
    return [(2 * dr.spot(x, y)[1] / (dr.su.shape[1] - 1) - 1, y / p.H, q, *dr.shape(x, y, q, m)) for x, y, q, m in DRAWN.get(p.name, ()) if q >= 0.028]


DRAWN = {}  # piece name -> the stars painted on it: (su, sv, size, the 2 x 2 they were drawn with)


def lay_true_edge(name):
    """After widen(): the distance to the open edge in studs of the cloth again (cords, seams and wear keep their width)."""
    def f(cv):
        p = SEWN[name]
        cv.edge = cv.edge / np.interp(cv.V, np.array(p.row_v), np.array(p.wide)).astype(np.float32)
    return f


class Drape:
    """Undoes the atlas's own distortion: at(su, sv) gives the 2 x 2 (in pixels, y down) that keeps a star a star on the cloth,
    as the mean of the rest and the moving poses (POSED), for the run pulls the train's sides askew."""

    def __init__(self, p):
        rest = np.array([[tuple(q) for q in row] for row in p.rows])
        su = np.array([np.array(c[:rest.shape[1]]) - n / 2 for c, n in zip(p.row_cum, p.row_len)])
        sv = np.array(p.row_v)[:, None] * p.H * np.ones_like(su)
        dt = np.stack([np.stack([np.gradient(q, axis=1), np.gradient(q, axis=0)], -1) for q in (su, sv)], -2)
        dt[..., 0, 0] = np.maximum(dt[..., 0, 0], 1e-3)
        g = []
        for pt in [rest, rest] + POSED.get(p.name, []):
            j = np.stack([np.gradient(pt, axis=1), np.gradient(pt, axis=0)], -1) @ np.linalg.inv(dt)
            g.append(np.swapaxes(j, -1, -2) @ j)
        self.area = np.sqrt(np.clip(np.linalg.det(g[0]), 0, None))  # studs of cloth to a stud of the painting
        w, v = np.linalg.eigh(sum(g) / len(g))
        a = (v * np.clip(w, 0.035, 8.0)[..., None, :] ** -0.5) @ np.swapaxes(v, -1, -2)
        e = np.concatenate([a[:, :1], a, a[:, -1:]], 1)  # smoothed over the folds, not across the open edges
        a = (e[:, :-2] + 2 * a + e[:, 2:]) / 4
        self.a = a * np.array([[1, -1], [-1, 1]])
        self.su, self.v = su, sv[:, 0]
        self.poses = [rest, rest] + POSED.get(p.name, [])
        h = p.H / 60
        fitted = self.a.copy()
        for j in range(rest.shape[0]):  # the specks and the lining's pattern, too, by how a small patch lies and not by one point
            for i in range(rest.shape[1]):
                fitted[j, i] = self.fit(float(np.clip(su[j, i], su[j, 0] + h, su[j, -1] - h)), float(np.clip(sv[j, 0], h, p.H - h)), 0.05)
        self.a = fitted

    def size(self, su, sv):
        """How much cloth lies there: (across, whole), 1 = true to scale."""
        j = min(int(np.interp(sv, self.v, np.arange(len(self.v)))), len(self.v) - 2)
        return float(self.area[j, min(self.a.shape[1] - 1, int(np.searchsorted(self.su[j], su)))])

    def spot(self, su, sv):
        """Where on the grid that is: (row, column), both with fractions."""
        f = float(np.clip(np.interp(sv, self.v, np.arange(len(self.v))), 0, len(self.v) - 1.001))
        j = int(f)
        return f, float(np.interp(su, self.su[j] + (self.su[j + 1] - self.su[j]) * (f - j), np.arange(self.su.shape[1])))

    def on_cloth(self, pt, su, sv):
        f, g = self.spot(su, sv)
        j, i = int(f), min(int(g), self.su.shape[1] - 2)
        f, g = f - j, g - i
        return (pt[j, i] * (1 - g) + pt[j, i + 1] * g) * (1 - f) + (pt[j + 1, i] * (1 - g) + pt[j + 1, i + 1] * g) * f

    def fit(self, su, sv, q):
        """at() for a star of size q: not from the one spot under its middle but from where its whole rim comes to lie. On a
        slanted, bending cloth (the train's sides) the two differ by half."""
        m = self.at(su, sv)
        for _ in range(3):
            ring = np.array([m @ (q * math.cos(t * math.pi / 8), q * math.sin(t * math.pi / 8)) for t in range(16)])
            g = np.zeros((2, 2))
            for pt in self.poses:
                w = np.array([self.on_cloth(pt, su + a, sv - b) for a, b in ring])
                j = np.linalg.lstsq(ring, w - w.mean(axis=0), rcond=None)[0].T  # the best flat map painting -> cloth
                g += j.T @ j
            w, v = np.linalg.eigh(g / len(self.poses))
            m = (v * np.clip(w, 0.035, 8.0) ** -0.5) @ v.T
        return m

    def shape(self, su, sv, q, m):
        """The long axis of a painted star over its short one, on the cloth itself, at rest and in the run (1 = as drawn; one that
        lies over a pleat has some of its own)."""
        out = []
        for pt in (self.poses[1], self.poses[min(3, len(self.poses) - 1)]):
            w = np.array([self.on_cloth(pt, su + a, sv - b) for a, b in ((m @ (q * math.cos(t * math.pi / 8), q * math.sin(t * math.pi / 8))) for t in range(16))])
            k = np.linalg.svd(w - w.mean(axis=0), compute_uv=False)
            out.append(float(k[0] / max(1e-6, k[1])))
        return out

    def at(self, su, sv):
        f = float(np.interp(sv, self.v, np.arange(len(self.v))))
        j = min(int(f), len(self.v) - 2)
        a, b = (self.a[k, min(self.a.shape[1] - 1, int(np.searchsorted(self.su[k], su)))] for k in (j, j + 1))
        return a + (b - a) * (f - j)


def star(d, x, y, r, n, rot, col, inner=0.40, tilt=0.0, m=None):
    """One star in satin stitch: each ray two halves, one side of the thread lit, the other in shade."""
    if m is None:
        m = np.eye(2)
    (ma, mb), (mc, md) = m.tolist()
    a0 = rot
    pts = []
    for k in range(2 * n):
        q = r * ((1.0 if n != 8 or (k // 2) % 2 == 0 else 0.62) if k % 2 == 0 else inner)
        a = a0 + math.pi * k / n
        ex, ey = math.cos(a) * q, math.sin(a) * q
        pts.append((x + ma * ex + mb * ey, y + mc * ex + md * ey))
    for k in range(2 * n):
        b, c = pts[k], pts[(k + 1) % (2 * n)]
        am = math.atan2((b[1] + c[1]) / 2 - y, (b[0] + c[0]) / 2 - x)
        lit = 0.86 + 0.24 * math.cos(am + 2.2) + (0.10 if k % 2 else -0.08)
        d.polygon([(x, y), b, c], fill=rgb(col, lit))
        if r > 13:  # satin stitch: the threads run slantwise from the ray's rib to its edge
            tip, notch = (b, c) if k % 2 == 0 else (c, b)
            m = int(math.hypot(tip[0] - x, tip[1] - y) / 4.2)
            for i in range(1, m):
                t = i / m
                p0 = (x + (tip[0] - x) * t, y + (tip[1] - y) * t)
                t2 = max(0.0, t - 0.22) / 0.78
                p1 = (notch[0] + (tip[0] - notch[0]) * t2, notch[1] + (tip[1] - notch[1]) * t2)
                d.line((*p0, *p1), fill=rgb(col, lit * (0.74 if i % 2 else 1.10)), width=2)


def lay_dusk(seed=3, reach=0.62, amount=0.75, col="#736F88"):
    """The cloth's own dye: night blue at the waist, turning to violet dusk at the hem in uneven clouds, with a faint milky
    band. It hardly pales: the light at the hem is the stars' own."""
    def f(cv):
        c = cloud(cv, seed)
        t = np.clip(1 - cv.V / reach, 0, 1)
        m = t ** 1.25 * (0.30 + 0.95 * c) * amount
        path = 0.20 + 0.10 * np.sin(cv.su * 1.7 + seed) + 0.05 * np.sin(cv.su * 4.1)
        m = m + 0.30 * np.exp(-((cv.V - path) / 0.075) ** 2) * c ** 1.5
        mix(cv, np.clip(m, 0, 0.72), col)
        cv.mul(1 - 0.12 * np.clip((cv.V - 0.45) / 0.55, 0, 1))
    return f


def lay_stars(seed=5, n=420, top=1.0, big=0.150, small=0.022, power=2.5, dust=2600, falls=9, edge=0.05, clear=(), size_top=0.45, great=(), bare=(), on=None, halo=1.15, bent=0):
    """The night sky: seed stitches, knots, stars and falling stars (a running stitch that ends in a star). The crowd
    grows to the hem: the chance of a star at height V is (1 - V) ** power times the cloudy field. great: set by hand, each in a
    ring of dark empty cloth `halo` times its size."""
    def f(cv):
        r = random.Random(seed)
        dr = Drape(SEWN[on]) if on else None
        lie = dr.at if on else lambda su, sv: np.eye(2)
        fit = dr.fit if on else lambda su, sv, q: np.eye(2)
        big_ones = great(SEWN[on]) if callable(great) else great

        def far(su, sv, a, b):  # on the cloth, not in the painting
            q = np.linalg.inv(lie(a, b)) @ (su - a, b - sv) if on else (su - a, sv - b)
            return math.hypot(*q)
        c = cloud(cv, seed + 40, (0.70, 0.30, 0.12))
        old = cv.img.copy()

        def dens(su, sv):
            x, y = cv.px(su, sv)
            i, j = min(cv.h - 1, max(0, int(y))), min(cv.w - 1, max(0, int(x)))
            v = sv / cv.H
            return max(0.0, 1 - v / top) ** power * (0.10 + 1.25 * c[i, j] ** 1.6) * (min(1.0, dr.size(su, sv)) if on else 1.0)

        def spot(lim=60):
            for _ in range(lim):
                sv = cv.H * top * r.random() ** 1.6
                h = cv.half_at(sv) - edge
                if h <= 0.02:
                    continue
                su = r.uniform(-h, h) if not cv.closed else r.uniform(-cv.W / 2, cv.W / 2)
                if sv > edge * 0.7 and r.random() < dens(su, sv) and not any(a < su / max(h, 0.01) < b for a, b in clear):
                    return su, sv
            return None
        holes = [(a * cv.half_at(v * cv.H), v * cv.H, q) for a, v, q in bare]  # a darn is not embroidered over
        placed = list(holes)

        def free(su, sv, q):
            return all(abs(sv - b) > 1.5 * (q + s) or far(su, sv, a, b) > 0.86 * (q + s) for a, b, s in placed)
        stars, dusty = [], []
        for k, (a, v, q, pts) in enumerate(big_ones):  # set by hand, in the light threads: they carry the pattern from afar
            su, sv = a * cv.half_at(v * cv.H), v * cv.H
            placed.append((su, sv, q * halo))
            stars.append((su, sv, q, pts, -math.pi / 2 + r.uniform(-0.25, 0.25), (PALE, CREAM, PALE, GOLD)[k % 4], 0.40 if pts > 4 else 0.28))
        for k in range(n):
            q = spot()
            if q is None:
                continue
            u = r.random()
            size = small + (big - small) * u ** 3.4 * (size_top + (1 - size_top) * (1 - q[1] / cv.H))
            if k < n * 0.035:  # the few great ones first
                size = big * r.uniform(0.72, 1.15) * (size_top + (1 - size_top) * (1 - q[1] / cv.H))
            if free(*q, size):
                placed.append((*q, size))
                pts = r.choices((4, 5, 6, 8), (5, 4, 3, 2 if size > 0.05 else 0))[0]
                stars.append((*q, size, pts, r.uniform(-0.5, 0.5) - math.pi / 2, r.choices((CREAM, GOLD, LILAC, PALE), (6, 4, 2.2, 1.6))[0],
                              r.uniform(0.30, 0.42) if pts > 4 else r.uniform(0.20, 0.30)))
        keep = [(a * cv.half_at(v * cv.H), v * cv.H, q * halo) for a, v, q, _ in big_ones]  # no dust round the great ones: they stand clear
        for _ in range(dust):
            q = spot(12)
            if q and all(abs(q[1] - b) > 1.5 * e or far(*q, a, b) > e for a, b, e in keep + holes):
                dusty.append((*q, r.uniform(0.003, 0.011), r.uniform(0, math.pi), r.choice((CREAM, GOLD, LILAC, GOLD)), r.uniform(0.55, 0.95)))
        trails = []
        for k in range(falls):  # falling stars: they start high, lean, and end among the others
            h0 = cv.H * r.uniform(0.60, 0.93)
            h1 = cv.H * r.uniform(0.16, 0.50)
            if h0 - h1 < 0.35:
                continue
            fr = -0.86 + 1.72 * (k + r.uniform(0.2, 0.8)) / falls
            lean = r.uniform(-0.16, 0.16)
            pts = []
            for i in range(26):
                t = i / 25
                sv = h0 + (h1 - h0) * t
                pts.append(((fr + lean * t * t) * (cv.half_at(sv) - edge), sv))
            trails.append((pts, r.uniform(0.055, 0.100), r.choice((4, 5, 6)), r.choice((GOLD, CREAM)), r.uniform(-0.3, 0.3) - math.pi / 2))
        if on:
            low = [q for _, sv, q, *_ in stars if sv < 0.25 * cv.H]
            print(f"  {on}: lowest quarter: {len(big_ones)} great stars, {len(low)} stars, {sum(q[1] < 0.25 * cv.H for q in dusty)} specks")
            if bent:  # where the cloth breaks over an edge no drawing helps: such a spot stays bare
                sewn = len(stars)
                stars = [e for k, e in enumerate(stars) if k < len(big_ones) or e[2] < 0.028 or max(dr.shape(*e[:3], fit(*e[:3]))) < bent]
                print(f"  {on}: {sewn - len(stars)} stars left out over sharp bends")
            DRAWN[on] = [(a, b, q, fit(a, b, q)) for a, b, q, *_ in stars]
        o = max(2.0, 0.008 * cv.ppu)

        def shadow(d):
            for su, sv, q, pts, rot, _, inn in stars:
                x, y = cv.px(su, sv)
                if q > 0.03:
                    star(d, x + o * 0.8, y + o, q * cv.ppu * 1.10, pts, rot, "#0E0F1C", inn * 1.2, m=fit(su, sv, q))
        cv.overlay(shadow, relief=0.0)
        dark = cv.img.copy()
        cv.img = old * 0.67 + dark * 0.33  # the pressed cloth round the stitches, not a black outline
        if halo > 1.3:  # the night is deeper round the great ones
            yy, xx = np.mgrid[0:cv.h, 0:cv.w].astype(np.float32)
            for su, sv, q in keep:
                x, y = cv.px(su, sv)
                m = np.linalg.inv(fit(su, sv, q)) / cv.ppu
                e = np.hypot(m[0, 0] * (xx - x) + m[0, 1] * (yy - y), m[1, 0] * (xx - x) + m[1, 1] * (yy - y)) / q
                cv.mul(1 - 0.42 * np.exp(-(e / 0.95) ** 4))  # a deeper tone of the cloth's own dye, so it is dyed with it
        base = cv.img.copy()

        def seeds(d):
            for su, sv, ln, a, col, k in dusty:
                x, y = cv.px(su, sv)
                dx, dy = lie(su, sv) @ (math.cos(a) * ln * cv.ppu, math.sin(a) * ln * cv.ppu)
                d.line((x - dx, y - dy, x + dx, y + dy), fill=rgb(col, k), width=max(1, int(0.007 * cv.ppu)))
        cv.overlay(seeds, relief=0.16)

        def threads(d):
            for pts, q, n_, col, rot in trails:
                for i in range(len(pts) - 1):
                    t = i / len(pts)
                    if i % 3 == 2 and i > 3:
                        continue
                    (a, b), (e, g) = cv.px(*pts[i]), cv.px(*pts[i + 1])
                    d.line((a, b, a + (e - a) * 0.8, b + (g - b) * 0.8), fill=rgb(col, 0.55 + 0.45 * t), width=max(2, int((0.006 + 0.010 * t) * cv.ppu)))
                x, y = cv.px(*pts[-1])
                star(d, x, y, q * cv.ppu, n_, rot, col, 0.34, m=fit(*pts[-1], q))
            for su, sv, q, pts, rot, col, inn in stars:
                x, y = cv.px(su, sv)
                m = fit(su, sv, q)
                if q < 0.028:  # a French knot
                    for e, o_, lit in ((q * 0.55 * cv.ppu, 0.0, 0.82), (q * 0.28 * cv.ppu, -0.35, 1.08)):
                        ring = [m @ (e * (math.cos(t * math.pi / 4) + o_), e * (math.sin(t * math.pi / 4) + o_)) for t in range(8)]
                        d.polygon([(x + a, y + b) for a, b in ring], fill=rgb(col, lit))
                else:
                    star(d, x, y, q * cv.ppu, pts, rot, col, inn, m=m)
                    if q > 0.085:  # the big ones have rays of single stitches between their points
                        for k in range(pts):
                            a = rot + math.pi * (2 * k + 1) / pts
                            r0, r1 = q * 0.55 * cv.ppu, q * (0.80 + 0.12 * ((k * 7) % 3)) * cv.ppu
                            e = m @ (math.cos(a), math.sin(a))
                            d.line((x + e[0] * r0, y + e[1] * r0, x + e[0] * r1, y + e[1] * r1), fill=rgb(col, 0.9),
                                   width=max(1, int(0.007 * cv.ppu)))
        cv.overlay(threads, relief=0.55)
        m = np.clip(np.abs(cv.img - base).sum(axis=2) / 0.10, 0, 1)
        lum = K.blur(old.mean(axis=2), 2.0)  # the folds go on over the thread
        cv.mul(1 + m * (np.clip(lum / max(1e-3, float(lum.mean())), 0.62, 1.22) - 1) * 0.8)
        n1, n2 = noise(cv, 0.10, seed + 9), noise(cv, 0.020, seed + 10)
        cv.mul(1 + m * 0.10 * n2)
        k = np.clip((n1 - 0.42) * 2.4, 0, 0.75) * m  # worn thread
        cv.img = cv.img * (1 - k[..., None]) + old * k[..., None]
    return f


def lay_hem_braid(width=0.052, col=GOLD, seed=8, edges=False):
    """A narrow couched braid at the very hem: two twisted cords, rubbed through where the hem meets the ground."""
    def f(cv):
        d = cv.sv if not edges else np.minimum(cv.sv, np.clip(cv.edge, 0, None))
        run = cv.su
        n = noise(cv, 0.08, seed)
        for at, w in ((width * 0.30, width * 0.24), (width * 0.86, width * 0.15)):
            m = np.clip((w - np.abs(d - at)) / (w * 0.45), 0, 1) * np.clip(1.25 - np.clip(n - 0.35, 0, 1) * 2.0, 0.15, 1)
            tw = 0.72 + 0.50 * (np.sin((run + d * 1.2) * 2 * math.pi / 0.034) > 0)
            cv.img = cv.img * (1 - m[..., None]) + P.hexf(col)[None, None, :] * tw[..., None] * m[..., None]
            cv.hgt = np.maximum(cv.hgt, m * 0.8)
        cv.mul(1 - 0.30 * np.exp(-((d - width * 1.25) / 0.018) ** 2))
    return f


def lay_threadbare(seed=5, reach=0.12, amount=0.8, col="#A9A8BC", edges=False, top=False, off_back=False):
    """Years of wear: patches along the hem (edges: the open sides too; top: both rims) where the nap is gone, the pale
    warp shows and the braid is rubbed off, frayed up into the cloth."""
    def f(cv):
        d = np.minimum(cv.sv, cv.H - cv.sv) if top else cv.sv
        if edges and not cv.closed:
            d = np.minimum(d, np.clip(cv.edge, 0, None))
        n, fine = noise(cv, 0.20, seed), noise(cv, 0.035, seed + 1)
        far = reach * np.clip(0.25 + 1.5 * n, 0, 1.3)
        m = np.clip((far - d) / (reach * 0.45) + 0.55 * fine - 0.15, 0, 1) * (far > reach * 0.2)
        if off_back:  # a ring's seam lies in the back, under the lacing
            m = m * np.clip((cv.edge - 0.35) / 0.15, 0, 1)
        warp = 0.80 + 0.32 * (np.sin(cv.su * 2 * math.pi / 0.020 + 2 * fine) > 0)
        cv.img = cv.img * (1 - (m * amount * 0.75)[..., None]) + P.hexf(col)[None, None, :] * (warp * (0.75 + 0.2 * fine))[..., None] * (m * amount * 0.75)[..., None]
        cv.hgt = cv.hgt * (1 - 0.7 * m)
    return f


def lay_darn(a=0.0, v=0.5, size=0.10, turn=0.2, seed=3, col="#7E84B4", tack="#C9BB98"):
    """A darn: a tear closed with a small woven net of paler thread, tacked round with uneven stitches."""
    def f(cv):
        su, sv = a * cv.half_at(v * cv.H), v * cv.H
        r = random.Random(seed)
        ca, sa = math.cos(turn), math.sin(turn)

        def pt(x, y):
            return cv.px(su + (x * ca - y * sa) * size, sv + (x * sa + y * ca) * size)
        x = ((cv.su - su) * ca + (cv.sv - sv) * sa) / size
        y = (-(cv.su - su) * sa + (cv.sv - sv) * ca) / size
        q = np.maximum(np.abs(x) / 0.80, np.abs(y))
        cv.mul(1 - 0.40 * np.exp(-((q - 1.12) / 0.16) ** 2))

        def draw(d):
            w = max(2, int(0.011 * cv.ppu))
            for k in range(9):
                t = -0.88 + 0.22 * k
                e = r.uniform(0.86, 1.10)
                d.line((*pt(t * 0.8, -e), *pt(t * 0.8 + r.uniform(-.04, .04), e)), fill=rgb(col, 0.74), width=w)
            for k in range(9):
                t = -0.88 + 0.22 * k
                e = r.uniform(0.70, 0.90)
                for i in range(6):
                    if (i + k) % 2:
                        continue
                    x0 = -e + 2 * e * i / 6
                    d.line((*pt(x0, t), *pt(x0 + 2 * e / 6, t)), fill=rgb(col, 1.0), width=w)
            for k in range(14):
                b = 2 * math.pi * k / 14
                cx, cy = math.copysign(abs(math.cos(b)) ** 0.5, math.cos(b)) * 0.86, math.copysign(abs(math.sin(b)) ** 0.5, math.sin(b)) * 1.04
                e = r.uniform(1.10, 1.26)
                d.line((*pt(cx * 0.90, cy * 0.90), *pt(cx * e, cy * e)), fill=rgb(tack, 0.85), width=w)
        cv.overlay(draw, relief=0.6)
    return f


def lay_damask(seed=4, cell=0.34, amount=0.16, relief=0.0, off_edge=0.0, on=None):
    """Tone on tone: moons and sprigs woven into the violet lining, each a little different, set unevenly."""
    def f(cv):
        r = random.Random(seed)
        lay = Image.new("L", (cv.w, cv.h), 0)
        d = ImageDraw.Draw(lay)
        dr = Drape(SEWN[on]) if on else None
        for j in range(int(cv.H / cell) + 2):
            for i in range(int(cv.W / cell) + 2):
                su, sv = -cv.W / 2 + (i + 0.5 * (j % 2)) * cell + r.uniform(-.05, .05), j * cell + r.uniform(-.05, .05)
                x, y = cv.px(su, sv)
                q = cell * r.uniform(0.17, 0.25) * cv.ppu
                a = r.uniform(0, 360)
                if on:  # drawn true to the cloth: sparser where the painting is wider than the cloth
                    if r.random() > dr.size(su, sv) * 1.15:
                        continue
                    m, a = dr.at(su, sv), math.radians(a)
                    if (i + j) % 3:
                        o = [m @ (q * math.cos(a + t * 0.41), q * math.sin(a + t * 0.41)) for t in range(11)]
                        d.line([(x + k[0], y + k[1]) for k in o], fill=255, width=max(2, int(q * 0.30)))
                    else:
                        for k in range(4):
                            e = m @ (math.cos(a + k * math.pi / 2) * q * 1.2, math.sin(a + k * math.pi / 2) * q * 1.2)
                            d.line((x, y, x + e[0], y + e[1]), fill=255, width=max(2, int(q * 0.22)))
                elif (i + j) % 3:
                    d.arc((x - q, y - q, x + q, y + q), a, a + 235, fill=255, width=max(2, int(q * 0.34)))
                else:
                    for k in range(4):
                        t = math.radians(a) + k * math.pi / 2
                        d.line((x, y, x + math.cos(t) * q * 1.2, y + math.sin(t) * q * 1.2), fill=255, width=max(2, int(q * 0.22)))
        m = np.asarray(lay, np.float32) / 255.0
        if off_edge:
            m = m * np.clip((cv.edge - off_edge) / 0.15, 0, 1)
        cv.mul(1 + amount * m)
        cv.hgt = cv.hgt + relief * m
        cv.mul(1 + 0.05 * np.sin(cv.su * 2 * math.pi / 0.022))
    return f
