"""Obsydianowy Smok (postac.smok_obsydian, mountskin_drake_obsidian): volcanic royalty for the blue drake. Signature: a ridge of
large knapped obsidian blades down the tail, turned left and right, every one broken once and mended with gold (kintsugi), on a slim
strap of black leather; it starts low under the capes, is tallest where they end and dies away to the tip of the tail. Up close: glassy
conchoidal flakes against matt black leather, a chamfron of one plate split and mended with gold, a gold torc on the neck, a low throne.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I smok_obsydian.py --out DIR [--only raw,quick | measure | ...] [--fast]

Variants: v1a = one row of blades, each turned the other way; v1b = two rows leaning apart. The base is smok_baza.py."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import smok_baza as B  # noqa: E402
from smok_baza import CX, DrakeSet, K, P, gold, lay_grain, leather  # noqa: E402
from kon_baza import lay_light_rim, lay_tooled  # noqa: E402

GOLD, GOLD_E, GOLD_D = "#CC9C40", "#FFEDBE", "#46300F"
METAL = "#B48C3C"
if "obsid" not in K.SLOTS:
    K.SLOTS.append("obsid")
K.SLOT_PROPS["obsid"] = (0.2, 0.0, 0.0, 0.0)


# ---------------------------------------------------------------------------------------------------------- painters
def tag(cv, key, k):
    """A map beside the colour (`ObsidianDrake.maps`): "glass" = polished stone, "gold" = metal."""
    old = cv.__dict__.get(key)
    k = np.array(np.broadcast_to(k, cv.U.shape), np.float32)
    cv.__dict__[key] = k if old is None else np.maximum(old, k)


def lay_flakes(size=0.17, seed=1, ring=False, pale=1.0):
    """Knapped volcanic glass: shell-shaped flakes struck off from the edges, each with its own tone, faint ripples round the point
    of the blow, a sharp pale ridge where two of them meet; grey smoke where the edge gets thin."""
    def f(cv):
        r = np.random.default_rng(seed + 40)
        x, y = cv.su / size, cv.sv / (size * 1.25)
        wob = 0.10 * P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.07), r)
        x, y = x + wob, y - wob
        gx, gy = np.floor(x), np.floor(y)
        a, b = np.full(cv.U.shape, 9.0), np.full(cv.U.shape, 9.0)
        px, py, t1, t2, t3 = (np.zeros(cv.U.shape) for _ in range(5))
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                p, q = gx + i, gy + j
                h = lambda m: np.modf(np.abs(np.sin(p * 127.1 + q * 311.7 + m * 74.7 + seed) * 43758.5))[0]  # noqa: B023,E731
                dx, dy = x - p - 0.5 - 0.8 * (h(1) - 0.5), y - q - 0.5 - 0.8 * (h(2) - 0.5)
                d = np.hypot(dx, dy)
                on = d < a
                b = np.where(on, a, np.minimum(b, d))
                px, py, t1, t2, t3 = np.where(on, dx, px), np.where(on, dy, py), np.where(on, h(3), t1), np.where(on, h(4), t2), np.where(on, h(5), t3)
                a = np.minimum(a, d)
        th = t2 * 2 * math.pi
        way = px * np.cos(th) + py * np.sin(th)  # across the flake, away from the blow
        tone = 0.030 + 0.085 * t1 ** 2 + 0.13 * np.clip(way + 0.25, 0, 1) ** 1.5
        lit = (t3 > 0.66) * np.clip(way + 0.40, 0, 1) * 0.36 * pale  # one flake in four faces the sky
        rip = np.hypot(px + 1.2 * np.cos(th), py + 1.2 * np.sin(th))
        rip = np.sin(rip * 26) * np.clip(way + 0.5, 0, 1) * 0.018
        cv.img = ((tone + lit + rip)[..., None] * np.array([0.96, 0.97, 1.10])).astype(np.float32)
        edge = b - a
        ridge = np.exp(-(edge / 0.040) ** 2)
        cv.img = L.mix(cv.img, "#B4B6C0", ridge * np.clip(0.16 + 0.65 * t1, 0, 1) * 0.55 * pale)
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.04), r)
        if ring:  # a closed blade: its two edges lie at U 0 and 0.5
            e = np.minimum(np.abs(cv.U - 0.5), np.minimum(cv.U, 1 - cv.U)) * cv.W
        else:
            e = np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge) - 0.03
        cv.img = L.mix(cv.img, "#7E7A80", smooth(0.055, 0.0, e) * np.clip(0.45 + 0.5 * n, 0, 1) * 0.75 * pale)
        if ring:  # the blade's two broad halves: one faces the sky, one the ground
            side = np.modf(cv.U * 2)[0]
            half_ = smooth(0.49, 0.53, side + 0.03 * wob)
            cv.mul(0.62 + 1.25 * half_)
            cv.img = cv.img + (0.075 * half_)[..., None] * np.array([0.95, 0.97, 1.12])
        cv.hgt = cv.hgt + 0.55 * np.clip(edge, 0, 0.6) + 0.35 * way - 0.3 * ridge
        tag(cv, "glass", 1.0)
    return f


def dist_line(cv, pts):
    """Studs from a broken line given in fractions (U, V) of the canvas."""
    d = np.full(cv.U.shape, 9.0)
    q = np.array(pts, float) * (cv.W, cv.H)
    x, y = cv.U * cv.W, cv.sv
    for a, b in zip(q[:-1], q[1:]):
        t = np.clip(((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / max(1e-9, ((b - a) ** 2).sum()), 0, 1)
        d = np.minimum(d, np.hypot(x - a[0] - t * (b[0] - a[0]), y - a[1] - t * (b[1] - a[1])))
    return d


def jag(a, b, seed, n=5, amp=0.05):
    r = np.random.default_rng(seed)
    a, b = np.array(a, float), np.array(b, float)
    t = np.linspace(0, 1, n + 1)[:, None]
    p = a + (b - a) * t
    s = np.array([-(b - a)[1], (b - a)[0]])
    p[1:-1] += s / (np.linalg.norm(s) + 1e-9) * r.uniform(-amp, amp, n - 1)[:, None]
    return p


def pour(cv, d, w, seed=1):
    """Gold in a crack or on a rim, `d` studs from its middle, `w` half its width: a raised round seam, dark along both sides, one
    hard reflection."""
    n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.06), np.random.default_rng(seed + 9))
    ww = w * (1 + 0.28 * n)
    cv.mul(1 - 0.7 * np.exp(-((d - ww * 1.25) / (w * 0.5)) ** 2))
    k = smooth(ww, ww * 0.72, d)
    q = np.clip(d / ww, 0, 1)
    c = L.mix(np.broadcast_to(P.hexf(GOLD), cv.img.shape), GOLD_D, smooth(0.35, 1.0, q) * 0.75)
    c = L.mix(c, GOLD_E, np.exp(-(q / 0.34) ** 2) * np.clip(0.60 + 0.55 * n, 0.1, 1))
    cv.img = cv.img * (1 - k[..., None]) + c * k[..., None]
    cv.hgt = cv.hgt * (1 - k) + k * (1.0 + 1.6 * np.sqrt(np.clip(1 - q * q, 0, 1)))
    tag(cv, "gold", k)
    if "glass" in cv.__dict__:
        cv.glass = cv.glass * (1 - k)


def lay_mend(lines, seed=1):
    """Kintsugi: [(points in fractions of the canvas, half width in studs)]."""
    def f(cv):
        for i, (pts, w) in enumerate(lines):
            pour(cv, dist_line(cv, pts), w, seed + i)
    return f


def lay_frame(width=0.045, sides="tblr", inset=0.04, seed=3):
    """A round gold rim along the edges of an open plate (its first `inset` studs are the turned-in edge)."""
    def f(cv):
        d = [x for s, x in (("b", cv.sv), ("t", cv.H - cv.sv), ("l", cv.half + cv.su), ("r", cv.half - cv.su)) if s in sides]
        d = np.min(d, axis=0)
        pour(cv, np.where(d < inset + width / 2, 0.0, d - inset - width / 2), width / 2, seed)
    return f


def lay_gold():
    def f(cv):
        tag(cv, "gold", 1.0)
    return f


def metal(seed, layers=(), rivets=None, dents=2, wear=10, col=METAL, sheen=("v", 0.62, 0.16, 0.55), **kw):
    return gold(seed, list(layers) + [lay_gold()], rivets, dents, wear, col=col, sheen=sheen, **kw)


def stone(seed, mend=(), frame=None, size=0.17, ring=False, pale=1.0, dens=1.0, extra=()):
    lay = [lay_flakes(size, seed, ring, pale)] + ([lay_mend(mend, seed)] if mend else []) + ([lay_frame(**frame)] if frame else []) + list(extra)
    return dict(kind="cloth", col="#101014", weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=dens, layers=lay)


def cracked_blade(seed):
    """A blade that broke once, across, with a splinter: both faces the same way."""
    r = np.random.default_rng(seed)
    out = []
    for u0 in (0.0, 0.5):
        a, b, c = r.uniform(0.24, 0.32), r.uniform(0.46, 0.58), r.uniform(0.74, 0.84)
        m = (u0 + 0.25, (a + b) / 2)
        out += [(jag((u0, a), m, seed + 1, 3, 0.03), 0.030), (jag(m, (u0 + 0.5, b), seed + 2, 3, 0.03), 0.034),
                (jag(m, (u0 + 0.17, c), seed + 3, 3, 0.02), 0.019)]
    return out


def shards(d, at):
    """Tooled into the flap: a crown of five standing shards."""
    for x, w, y in ((0.10, 0.09, 0.52), (0.29, 0.10, 0.76), (0.50, 0.12, 1.0), (0.71, 0.10, 0.76), (0.90, 0.09, 0.52)):
        t = (x - 0.5) * 0.34
        d.polygon([at(p, q) for p, q in ((x - w * 0.62, 0.20), (x - w + t * 0.55, 0.20 + (y - 0.2) * 0.62), (x + t, y), (x + w + t * 0.55, 0.20 + (y - 0.2) * 0.55), (x + w * 0.62, 0.20))], fill=255)
    d.polygon([at(p, q) for p, q in ((0.02, 0.0), (0.98, 0.0), (0.96, 0.13), (0.04, 0.13))], fill=255)


def shards_cut(d, at):
    w = int(0.018 * at.s)
    for x, y in ((0.10, 0.52), (0.29, 0.76), (0.50, 1.0), (0.71, 0.76), (0.90, 0.52)):
        t = (x - 0.5) * 0.34
        d.line([at(x, 0.22), at(x + t * 0.5 + 0.015, 0.20 + (y - 0.2) * 0.55), at(x + t, y - 0.06)], fill=255, width=w)


def styles():
    st = B.base_styles(metal=METAL)
    for k in ("pommel", "stirrup", "nail"):
        st[k] = metal(30 + len(k), [], None, 1, 10)
    st["cantle"] = stone(5, [(jag((0.60, 0.05), (0.54, 0.98), 3, 6, 0.05), 0.030), (jag((0.565, 0.45), (0.22, 0.92), 4, 5, 0.05), 0.022), (jag((0.57, 0.55), (0.86, 0.80), 6, 4, 0.05), 0.020)], None, 0.20)
    st["bowrim"] = metal(41, [], None, 0, 6, sheen=None)
    st["tread"] = metal(42, [], None, 1, 20, col="#5E4418", sheen=None)
    rub = "#6E5F55"
    for sd in (-1, 1):
        st["flap%d" % sd] = leather("#2B2524", 3, layers=[lay_grain(k=0.16, col=rub), lay_tooled(-sd, shards, shards_cut, box=(-0.24, 0.10, 0.22, 0.62), ground="#0F0C0C", raised="#8A6C36"),
                                                      lay_frame(0.034, "blr", 0.045)], stitch=False, rub=0.30, rub_col=rub)
    for k in range(4):
        st["blade%d" % k] = stone(10 + k, cracked_blade(20 + 7 * k), None, 0.15 + 0.02 * k, True, dens=1.0)
    st["chip"] = stone(17, [], None, 0.12, True)
    st["spine"] = leather("#1A1616", 21, layers=[lay_grain(k=0.20, col=rub), L.lay_stitches((0.21,), seed=6, col="#7A6236"), lay_frame(0.034, "lr", 0.13)], stitch=False, rub=0.22, rub_col=rub)
    st["socket"] = metal(43, [], None, 0, 5, sheen=None)
    st["hipstrap"] = leather("#1E1919", 24, layers=[lay_grain(k=0.18, col=rub), lay_frame(0.030, "lr", 0.05)], stitch=False, rub=0.3, rub_col=rub)
    st["hip"] = stone(25, [(jag((0.10, 0.62), (0.88, 0.36), 9, 6, 0.05), 0.028), (jag((0.46, 0.50), (0.62, 0.95), 4, 4, 0.04), 0.020)], dict(width=0.055, inset=0.045), 0.17)
    st["breast"] = stone(26, [(jag((0.36, 0.03), (0.60, 0.97), 12, 7, 0.06), 0.034), (jag((0.46, 0.42), (0.92, 0.66), 5, 4, 0.05), 0.024), (jag((0.52, 0.66), (0.14, 0.86), 6, 4, 0.05), 0.020)], dict(width=0.060, sides="blr", inset=0.045), 0.22)
    st["breastside"] = stone(27, [(jag((0.10, 0.40), (0.92, 0.62), 15, 5, 0.05), 0.024)], dict(width=0.055, sides="blr", inset=0.045), 0.19)
    for k in range(2):
        st["lame%d" % k] = stone(28 + k, [(jag((0.62 - 0.3 * k, 0.05), (0.40 + 0.2 * k, 0.95), 16 + k, 6, 0.05), 0.026), (jag((0.5, 0.5), (0.95 - 0.9 * k, 0.70), 7, 4, 0.05), 0.018)], dict(width=0.055, inset=0.045), 0.19)
    st["torc"] = metal(44, [lay_twist()], None, 0, 4, sheen=None)
    st["knob"] = metal(45, [], None, 0, 4)
    st["front-1"] = stone(31, [], None, 0.13)
    st["front1"] = stone(32, [], None, 0.14)
    st["seam"] = metal(46, [], None, 0, 3, sheen=None, col="#C9962F")
    st["hornring"] = metal(47, [], None, 0, 4, sheen=None)
    st["greave"] = stone(33, [(jag((0.25, 0.05), (0.70, 0.95), 18, 6, 0.04), 0.022)], dict(width=0.050, inset=0.045), 0.14)
    st["gem"] = stone(34, [], None, 0.10)
    return st


def lay_twist(n=9):
    """Two bars wound round each other: slanted grooves round a heavy ring (V runs along it)."""
    def f(cv):
        ph = cv.sv / 0.16 + cv.U * 2
        g = np.abs(np.modf(ph + 50)[0] - 0.5) * 2
        cv.mul(1.15 - 0.80 * np.exp(-((1 - g) / 0.22) ** 2))
        cv.img = L.mix(cv.img, GOLD_E, np.exp(-((g - 0.25) / 0.16) ** 2) * 0.55)
        cv.hgt = cv.hgt + 1.8 * (1 - g ** 2.5)
    return f


# ---------------------------------------------------------------------------------------------------------- the set
class ObsidianDrake(DrakeSet):
    CANTLE = 0.26, 8

    def __init__(self, variant):
        super().__init__()
        self.two = variant == "v1b"
        self.rough = variant.startswith("v1")

    # one knapped blade: height along it, half width left and right, the ridges' place and height; rows are never level, so every flake
    # catches the light on its own
    CUTS = ((0.00, 0.62, 0.62), (0.12, 0.92, 0.80), (0.28, 1.00, 1.04), (0.43, 0.82, 0.94), (0.58, 0.70, 0.64), (0.74, 0.42, 0.50), (0.89, 0.19, 0.22))

    def blade(self, name, root, d, face, ln, w, th, bind, part, k=0, bury=0.05, small=False):
        """A blade of volcanic glass from `root` along d, its broad face toward `face`; w = its half width. Leaf-shaped, askew, each
        facet flat."""
        r = np.random.default_rng(300 + k * 11)
        d = unit(d)
        x = unit(np.cross(d, face))
        n = np.cross(x, d)
        n = n * np.sign(n @ np.asarray(face, float))
        rows = []
        cuts = self.CUTS if not small else self.CUTS[:6:2]
        for i, (h, a, b) in enumerate(cuts):
            j = r.uniform(-0.030, 0.030, 6) * (i > 0)
            m1, m2 = -0.17 + r.uniform(-0.12, 0.08), 0.15 + r.uniform(-0.08, 0.12)
            t = th * (1.0 - 0.45 * h) * r.uniform(0.85, 1.15)
            c = root + d * (ln * h - bury * (i == 0)) + x * w * 0.10 * math.sin(5 * h + k)
            pt = ((-a, 0), (m1, 1), (m2, 0.80), (b, 0), (m2, -1), (m1, -0.95))
            rows.append([c + x * w * u + n * t * v + d * ln * q for (u, v), q in zip(pt, j)])
        tip = root + d * ln + x * w * (0.18 if k % 2 else -0.12)
        style = "chip" if small else "blade%d" % (k % 4)
        p = self.st.grid(name, np.array(rows), "obsid", style, bind, part, closed=True, uv="norm", share=style, inside=root + d * ln * 0.4, caps=(None, tip), dens=1.9)
        p.flat = True
        return p

    def socket(self, name, root, d, face, w, th, bind, part, h=0.075):
        """The gold setting at a blade's foot."""
        d = unit(d)
        x = unit(np.cross(d, face))
        n = np.cross(x, d)
        rows = []
        for q, k in ((-0.05, 1.32), (h * 0.55, 1.24), (h, 1.02)):
            rows.append([root + d * q + x * (w * u * k) + n * (th * v * k * 1.15 + 0.012 * v) for u, v in ((-0.95, 0), (-0.5, 1), (0.5, 1), (0.95, 0), (0.5, -1), (-0.5, -1))])
        self.st.grid(name, np.array(rows), "goldp", "socket", bind, part, closed=True, uv="norm", share="socket", inside=root + d * h * 0.4, dens=1.0)

    # ------------------------------------------------------------------------------------------------ the ridge
    # place along the spine, height of the blade, its half width, how far it leans back (0 = straight up). Seen from the player's camera each
    # stands clear of the next one: about its own height apart
    RIDGE = (1.54, 0.62, 0.23, 0.42), (2.04, 1.25, 0.36, 0.16), (2.56, 1.40, 0.38, 0.06), (3.05, 1.08, 0.32, 0.05), (3.50, 0.74, 0.23, 0.08)
    SCUTES = (0.52, 0.17), (0.86, 0.165), (1.19, 0.16)  # under a cape the ridge is only low cut stones in gold: place, half length
    STRAP = 0.04, 3.86  # where the strap that carries them starts and ends

    def ridge(self):
        """Black leather down the spine, over the drake's own white spikes, and the blades in gold settings on it; the ice-white tail beside
        it stays bare: black glass reads on nothing better."""
        st = self.st
        s = np.linspace(*self.STRAP, 26)
        half = np.interp(s, (0.0, 1.2, 2.2, 3.2, 3.86), (0.20, 0.20, 0.21, 0.17, 0.08))
        q = np.linspace(-1, 1, 5)
        mid = np.array([self.tl(x, 0, 0)[0] for x in s])
        rows, nn = [], []
        for x, w, m in zip(s, half, mid):
            r = np.linalg.norm(m - self.along(x)[0])
            p, n = self.tl(np.full(5, x), np.degrees(q * w / r), 0.030 + 0.015 * (np.abs(q) < 0.9))
            rows.append(p)
            nn.append(n)
        rows, nn = np.array(rows), np.array(nn)
        b = L.surface_bind(st, self.back, 60)
        st.plate("spinestrap", rows, "hide", "spine", b, "Grzbiet", nn, thick=0.13, sides="tblr", dens=0.7)
        for i, (x, ln, w, lean) in enumerate(self.RIDGE):
            o, ax, up = self.along(x)
            root, _ = self.tl(x, 0, 0.035)
            bb = L.point_bind(st, root - up * 0.1, self.back, 60)
            th = 0.030 + 0.075 * ln
            d0 = V(0, math.cos(lean), math.sin(lean))
            if self.two:
                for sd in (-1, 1):
                    r2, _ = self.tl(x, 14 * sd, 0.03)
                    d, face = unit(d0 + V(sd * 0.52, 0, 0)), V(sd * 0.35, 0.3, 1.0)
                    self.blade(f"blade{i}{sd}", r2, d, face, ln * 0.95, w * 0.80, th * 0.9, bb, "Ostrza", k=2 * i + (sd > 0))
                    self.socket(f"socket{i}{sd}", r2, d, face, w * 0.70, th * 0.9, bb, "Ostrza")
                continue
            sd = 1 if i % 2 else -1
            # (they lean so far apart that their points stand clear of the tail on both sides: that is what is seen from 35 studs)
            d, face = unit(d0 + V(sd * (0.66 if i else 0.36), 0, 0)), V(sd * 0.30, 0.30, 1.0)
            self.blade(f"blade{i}", root, d, face, ln, w, th, bb, "Ostrza", k=i)
            self.socket(f"socket{i}", root, d, face, w * 0.80, th, bb, "Ostrza")

        for i, (x, ln) in enumerate(self.SCUTES):  # a low six-sided stone, its table askew
            root, n = self.tl(x, 0, 0.040)
            ax = self.along(x)[1]
            ax = unit(ax - n * (ax @ n))
            y = np.cross(n, ax)
            a = np.radians(np.arange(0, 360, 60))
            ring = lambda k, h: [root + ax * ln * k * math.cos(q) + y * 0.125 * k * math.sin(q) + n * (h + 0.014 * math.cos(q + i)) for q in a]  # noqa: B023,E731
            bb = L.point_bind(st, root - n * 0.1, self.back, 60)
            st.grid(f"scuterim{i}", np.array([ring(1.16, -0.03), ring(1.12, 0.022), ring(0.86, 0.026)]), "goldp", "socket", bb, "Ostrza", closed=True, uv="norm", share="scuterim", inside=root - n * 0.1)
            st.grid(f"scute{i}", np.array([ring(0.92, 0.0), ring(0.84, 0.045), ring(0.46, 0.078)]), "obsid", "gem", bb, "Ostrza", closed=True, uv="norm", share="scute", inside=root - n * 0.1,
                    caps=(None, root + n * 0.082), dens=1.6).flat = True

    # ------------------------------------------------------------------------------------------------ croup
    def hipstraps(self):
        """What holds the hip plates: a gold-edged strap a side, out from under the cantle."""
        for sd in (-1, 1):
            v = np.linspace(-0.02, 0.36, 5)
            t = 0.50 + 0.10 * np.linspace(0, 1, 5)
            P0, N = self.cr(np.clip(v, 0, 1)[:, None], (t[:, None] + np.array([-0.075, -0.03, 0.03, 0.075])[None]) * sd, 0.045)
            P0[0] -= N[0] * 0.05
            self.st.plate(f"hipstrap{sd}", P0[:, ::-sd], "hide", "hipstrap", self.b_croup, "Paski", N[:, ::-sd], thick=0.05, sides="lr", share="hipstrap", dens=1.0)

    def hips(self):
        """A plate of glass on each haunch with three blades that stand out past any cape."""
        for sd in (-1, 1):
            p, n = self.cr(0.40, 0.60 * sd, 0.05)
            b = self.rigid(p, self.croup_skin, 60)
            u = unit(V(0, 1, 0) - n * n[1])
            x = np.cross(u, n)  # (+ = toward the head on one side, the tail on the other)
            back = x * np.sign(x[2])
            q = np.linspace(-1, 1, 7)
            rows = []
            for y in (-0.42, -0.22, 0.0, 0.2, 0.36):
                half = 0.34 * math.sqrt(max(0.05, 1 - (abs(y + 0.02) / 0.46) ** 1.6))
                r = [p + u * y + back * half * e - n * (0.55 * (half * e) ** 2 + 0.35 * y ** 2) + n * 0.06 for e in q]
                rows.append(r)
            rows = np.array(rows)
            nn = L.grid_normals(rows, n)
            self.st.plate(f"hipplate{sd}", rows[:, ::int(np.sign((np.cross(back, u) @ n)) or 1)], "obsid", "hip", b, "Biodra", nn, thick=0.05, uv="norm", share="hip", dens=1.4)
            for j, (a, h, ln, d) in enumerate(((0.02, 0.13, 0.86, (0.80, 0.42, 0.45)), (0.05, -0.10, 0.62, (0.86, 0.02, 0.48)))):
                root = p + back * a + u * h + n * 0.06
                d = unit(V(*d) * [sd, 1, 1])
                face = V(0.0, 0.45, 1.0)
                w, th = 0.03 + 0.22 * ln, 0.03 + 0.07 * ln
                self.blade(f"bladeh{sd}{j}", root, d, face, ln, w, th, b, "Ostrza", k=j + (sd > 0))
                self.socket(f"socketh{sd}{j}", root, d, face, w, th, b, "Ostrza")

    # ------------------------------------------------------------------------------------------------ neck and breast
    def torc(self):
        """A heavy twisted torc round the root of the neck, its two knobs over the breast."""
        st = self.st
        f = np.linspace(-164, 164, 25)
        s = 0.31 + 0.03 * np.cos(np.radians(f))
        p, n = self.nk(s, f, 0.095 + 0.055 * np.exp(-((np.abs(f) - 55) / 30) ** 2))
        for _ in range(3):
            p[1:-1] = (p[:-2] + p[2:] + 2 * p[1:-1]) / 4 + n[1:-1] * 0.004
        b = L.surface_bind(st, self.neck_skin, 160)
        t = st.tube("torc", p, 0.082, "goldp", "torc", b, "Obroza", sides=7, dens=0.7)
        t.soft = True
        for sd, i, j in ((-1, 0, 1), (1, -1, -2)):
            d = unit(p[i] - p[j])
            x = unit(np.cross(d, V(0, 1, 0.1)))
            y = np.cross(d, x)
            rows = [[p[i] + d * h + (x * math.cos(a) + y * math.sin(a)) * r for a in np.linspace(0, 2 * math.pi, 9)[:-1]] for h, r in ((-0.03, 0.085), (0.0, 0.125), (0.09, 0.135), (0.15, 0.085))]
            st.grid(f"torcknob{sd}", np.array(rows), "goldp", "knob", b, "Obroza", closed=True, uv="norm", share="knob", inside=p[i] + d * 0.06, caps=(None, p[i] + d * 0.17))

    def breast(self):
        """Three plates of glass hung from the torc: the great one was split from top to bottom and poured shut."""
        st = self.st
        q = np.linspace(-1, 1, 9)
        for name, a0, a1, y1, y0, off, style in (("lameb1", 22, 62, 3.30, 2.62, 0.055, "breastside"), ("lameb-1", -62, -22, 3.30, 2.62, 0.055, "breastside"), ("lamebreast", -36, 36, 3.42, 2.28, 0.105, "breast")):
            f = np.linspace(0, 1, 5)[:, None]
            mid, half = (a0 + a1) / 2, (a1 - a0) / 2
            shape = (0.62 + 0.55 * f - 0.17 * f ** 2) if style == "breast" else (0.80 + 0.2 * f)
            y = y0 + (y1 - y0) * f + (0.30 if style == "breast" else 0.14) * np.abs(q[None]) ** 1.5 * (1 - f)
            if style == "breast":  # its upper edge dips between the knobs of the torc
                y = y - 0.24 * (1 - np.abs(q[None])) * f ** 2
            P0, N = self.ch(y, mid + q[None] * half * shape, off - 0.05 * f)
            st.plate(name, P0, "obsid", style, self.b_chest, "Napiersnik", N, thick=0.055, sides="blr", uv="norm", share=style, dens=1.4)

    def shoulders(self):
        """Two lapped plates of glass a shoulder, clear of the boots; half with the leg, half with the body."""
        st = self.st
        q = np.linspace(-1, 1, 8)
        for sd in (-1, 1):
            for k, (y1, y0, z0, z1) in enumerate(((3.42, 2.66, -1.98, -1.12), (2.80, 2.16, -1.92, -1.16))):
                f = np.linspace(0, 1, 5)[:, None]
                y = y0 + (y1 - y0) * f + 0.22 * np.abs(q[None]) ** 2 * (1 - f) - 0.16 * np.abs(q[None]) ** 2.2 * f * (k == 0)
                z = (z0 + z1) / 2 + q[None] * (z1 - z0) / 2 * (0.94 + 0.06 * f)
                P0, N = self.sh(sd, y, z, 0.095 - 0.055 * f - 0.030 * k)
                at = P0[2, 4]
                leg, body = self.rigid(at, self.shoulder_skin, 80), self.b_chest(np.repeat(P0[4, 2:6], 1, 0)).mean(0)
                mix = 0.55 - 0.15 * k

                def b(pos, leg=leg, body=body, mix=mix):
                    return leg(pos) * (1 - mix) + body * mix
                st.plate(f"lame{k}{sd}", P0[:, ::-sd], "obsid", "lame%d" % k, b, "Naramienniki", N[:, ::-sd], thick=0.055, sides="tblr", uv="norm", share="lame%d" % k, dens=1.3)

    # ------------------------------------------------------------------------------------------------ head
    def chamfron(self):
        """One plate of glass over the face, split from the brow to the nose; its halves stand a little apart in height, the gold holds them."""
        st, b = self.st, self.b_head
        s = np.linspace(0.12, 0.88, 9)
        wide = np.interp(s, (0.12, 0.3, 0.5, 0.7, 0.88), (30, 44, 40, 44, 26))
        crack = 9 * np.array([0.1, -0.8, 0.5, 1.2, -0.4, 0.7, -0.9, 0.3, 0.0])
        for sd in (-1, 1):
            q = np.linspace(0, 1, 6)
            t = crack[:, None] + (sd * wide - crack)[:, None] * q[None]
            P0, N = self.fc(s[:, None], t, 0.055 + (0.022 if sd > 0 else 0.0) + 0.015 * (1 - q[None]))
            st.plate(f"front{sd}", P0[:, ::sd], "obsid", "front%d" % sd, b, "Naczolek", N[:, ::sd], thick=0.06, uv="norm", dens=1.7).flat = True
        p, _ = self.fc(s, crack, 0.085)
        ends = [self.fc(s[0] - 0.03, crack[0], 0.02)[0], self.fc(s[-1] + 0.03, crack[-1], 0.02)[0]]
        st.tube("seam", np.concatenate([[ends[0]], p, [ends[1]]]), 0.034, "goldp", "seam", b, "Naczolek", sides=5, dens=1.2)

    def horns(self):
        """Two gold rings on each horn and a cap on its tip."""
        st, m, b = self.st, self.st.m, self.b_head
        for sd in (-1, 1):
            p = m.pos[self.main & (m.vgroup == "head") & ((m.pos[:, 0] - self.HEAD) * sd > 0.30) & (m.pos[:, 1] > 5.42) & (m.pos[:, 2] > -2.3)]
            c = p.mean(0)
            ax = np.linalg.svd(p - c, full_matrices=False)[2][0]
            ax = ax * np.sign(ax[1])
            t = (p - c) @ ax
            self.horn_axis = c, ax, t.min(), t.max()

            def cut(h):  # its middle and thickness there: the mean of its outline, spikes at its foot left out
                k = np.abs(t - h) < 0.06
                q = p[k] - (t[k] - h)[:, None] * ax
                o = np.median(q, 0)
                for _ in range(8):
                    d = np.linalg.norm(q - o, axis=1)
                    q1 = q[d < np.percentile(d, 85)]
                    o = (q1.min(0) + q1.max(0)) / 2
                    o = o - ax * ((o - c) @ ax - h)
                return o, float(np.percentile(np.linalg.norm(q1 - o, axis=1), 90)) + 0.012
            x = unit(np.cross(ax, V(0, 0, 1)))
            y = np.cross(ax, x)
            ring = lambda o, r: [o + (x * math.cos(a) + y * math.sin(a)) * r for a in np.linspace(0, 2 * math.pi, 9)[:-1]]  # noqa: B023,E731
            lo, hi = t.min(), t.max()
            for k, h in enumerate((lo + 0.40 * (hi - lo), lo + 0.56 * (hi - lo))):
                o, r = cut(h)
                print("horn", sd, k, o.round(2), round(r, 3))
                g = np.array([ring(o - ax * 0.045, r * 0.9), ring(o - ax * 0.035, r * 1.12), ring(o + ax * 0.035, r * 1.08), ring(o + ax * 0.045, r * 0.85)])
                st.grid(f"hornring{sd}{k}", g, "goldp", "hornring", b, "Naczolek", closed=True, uv="norm", share="hornring", inside=o)
            (o0, r0), (o1, r1) = cut(hi - 0.26), cut(hi - 0.10)
            g = np.array([ring(o0 - ax * 0.02, r0 * 0.9), ring(o0, r0 * 1.15), ring(o1, r1 * 1.05)])
            st.grid(f"hornringcap{sd}", g, "goldp", "hornring", b, "Naczolek", closed=True, uv="norm", share="hornring", inside=o0, caps=(None, p[t.argmax()] + ax * 0.05))

    # ------------------------------------------------------------------------------------------------ legs
    def greaves(self):
        """Splints of glass on the four shins, held by a gold ring at the ankle."""
        st = self.st
        for sd in (-1, 1):
            for front in (True, False):
                sh, skin = self.limb(sd, front)
                t = np.linspace(-0.27, 0.27, 7) + (0.0 if front else 0.0)
                pt = np.clip(np.cos(t * 2 * math.pi), 0, 1)
                rows = np.array([sh.at(h + (0.13 * pt ** 3 if h > 0.7 else 0), t % 1.0, o) for h, o in ((0.20, 0.050), (0.50, 0.050), (0.80, 0.060))])
                c = rows.reshape(-1, 3).mean(0) + V(0, 0, 0.12)
                b = self.rigid(c, skin, 60)
                nn = unit((rows - rows.mean(1, keepdims=True) + V(0, 0, -0.10)) * [1, 0, 1])
                st.plate(f"greave{sd}{front}", rows, "obsid", "greave", b, "Nagolenniki", nn, thick=0.06, uv="norm", share="greave", dens=1.0)
                a = np.linspace(0, 1, 11)[:-1]
                g = np.array([sh.at(h, a, o) for h, o in ((0.13, 0.0), (0.145, 0.055), (0.235, 0.055), (0.25, 0.0))])
                st.grid(f"ringleg{sd}{front}", g, "goldp", "hornring", b, "Nagolenniki", closed=True, uv="norm", share="legring", inside=g.reshape(-1, 3).mean(0))

    def crest(self):
        """Seven short shards along the top of the cantle: the back of a throne."""
        b = self.b_saddle
        ct = self.cantle_top
        for j, i in enumerate((2, 3, 4, 5, 6, 7, 8)):
            e = abs(i - 5)
            p = ct[i]
            d = unit(V((p[0]) * 0.75, 1.0, 0.22))
            self.blade(f"bladet{j}", p + V(0, 0.01, 0), d, V(0, 0.1, 1), 0.22 - 0.028 * e, 0.062, 0.036, b, "Siodlo", k=30 + j, small=True)

    def signature(self):
        self.ridge()
        self.hipstraps()
        self.hips()
        self.torc()
        self.breast()
        self.shoulders()
        self.chamfron()
        self.horns()
        self.greaves()

    def saddle(self):
        super().saddle()
        self.crest()

    # ------------------------------------------------------------------------------------------------ maps
    def maps(self):
        """What the painters tagged, as maps of the atlas: every piece is painted once more, only the tags are kept."""
        sty, out, done = styles(), {}, set()
        for k, p in enumerate(self.st.pieces):
            if p.kind != "grid" or p.rect in done:
                continue
            done.add(p.rect)
            x, y, w, h = [int(q) for q in p.rect]
            cv = P.Canvas(w * 2, h * 2, p.W, p.H, row_v=p.row_v if p.uvmode == "trap" else None, row_len=p.row_len if p.uvmode == "trap" else None, closed=p.closed, seed=k * 7 + 1)
            P.paint_piece(cv, sty[p.style], p.fold, p.row_v)
            for key in ("glass", "gold"):
                if key in cv.__dict__:
                    a = cv.__dict__[key].astype(np.float32).reshape(h, 2, w, 2).mean((1, 3))
                    y0, x0 = max(0, y - 3), max(0, x - 3)  # (with a bleed, like the colour)
                    a = np.pad(a, 3, mode="edge")[y0 - y + 3:, x0 - x + 3:]
                    m = out.setdefault(key, np.zeros((L.ATLAS, L.ATLAS), np.float32))
                    s = m[y0:y0 + a.shape[0], x0:x0 + a.shape[1]]
                    s[:] = a[:s.shape[0], :s.shape[1]]
        return out

    def finish(self, paths):
        """Glass is smooth and no metal; gold is metal wherever it lies, on leather and in the cracks, too."""
        from PIL import Image
        m = {k: v[..., None] for k, v in self.maps().items()}
        mr = np.asarray(Image.open(paths[2]).convert("RGB"), np.float32) / 255
        lum = np.asarray(Image.open(paths[0]).convert("L"), np.float32)[..., None] / 255
        put = lambda a, k, rough, met: a * (1 - k) + np.concatenate([0 * k, rough + 0 * k, met + 0 * k], -1) * k  # noqa: E731
        mr = put(mr, m["glass"], 0.17, 0.0)
        mr = put(mr, m["gold"], 0.42 - 0.16 * smooth(0.25, 0.75, lum), 0.92)
        Image.fromarray((np.clip(mr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(paths[2])


NOT_WORN = ("Ostrza", "Strzemiona", "Naczolek", "Obroza", "Biodra", "Nagolenniki", "Wodze")
CLOSE = [("grzbiet od tylu", 172, 30, (0, 2.6, 2.4), 3.4), ("ostrza ze zlotymi peknieciami", 140, 18, (0, 2.6, 2.6), 2.2), ("naczolek", 32, 18, (-0.05, 4.95, -2.5), 2.0),
         ("obroza i piers", 12, 4, (0, 3.2, -1.9), 2.6), ("siodlo i strzemie", 90, 14, (0.6, 3.1, -0.1), 2.6), ("tron siodla", 160, 30, (0, 3.7, 0.7), 2.4),
         ("naramiennik", 70, 8, (0.9, 2.9, -1.4), 2.2), ("biodro", 120, 16, (0.9, 2.9, 1.2), 2.4)]

if __name__ == "__main__":
    B.run(ObsidianDrake, styles, "gear_mountskin_drake_obsidian", "Obsydianowy Smok", "art/mounts/gear/gear_mountskin_drake_obsidian.glb", "v2", close=CLOSE, not_worn=NOT_WORN, beside="nad grzbietem")
