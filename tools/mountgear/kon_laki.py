"""Barwy Lak (postac.konie_laki, mountskin_meadow): the horse of a herb gatherer coming back from the summer meadows.
Signature: two wide wicker panniers on the flanks, heaped with herbs and field flowers past the horse's outline, and a thick wreath
of the same flowers round the neck. Green wool with an embroidered border of field plants, ribbons in the mane and round the tail,
bunches of herbs drying at the saddle.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I kon_laki.py --variant v1 --out DIR [--only sheet,close,...] [--fast]

Saddle, girth, stirrups: kon_baza.py; the cloth's cut over the old stirrup: kon_kupiec.Merchant.skirt. The border is not painted in
the atlas's own frame: `ClothMap` measures the cloth piece point by point, the border is drawn once (`border_tile`) and laid at true
size along the real edge, so it can neither stretch nor lean round the stirrup.
A flower is a solid head (18-30 triangles), never a flat card; heads grow in clumps of one kind (`KINDS`)."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
from kon_baza import P, ZL, base_styles, lay_light_rim, lay_tooled, leather, run, steel  # noqa: E402
from kon_kupiec import Merchant, cloth, lay_road_dust, lay_rust, noise  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

WOOL, WOOL_D, STRAW, LINEN, POPPY, CORN, HEATH = "#50633A", "#2C3B25", "#C2A052", "#D6CAA4", "#8F3022", "#5563A2", "#8468A4"
LEAF, LEAF_D, SAGE, WICKER = "#586A36", "#38482A", "#84906A", "#B08650"
VARIANT = "v1"


# ---------------------------------------------------------------------------------------------------------- the border
TILE, BAND = 1.02, 0.30  # studs: the length of one repeat, the height of the border


def border_tile(ppu=420):
    """One repeat of the embroidery as an RGBA picture (row 0 = the free edge): a wavy stem that carries a yarrow, an ear of wheat, a
    poppy and a cornflower, all from the side as in old crewel work, between two couched cords."""
    w, h = int(TILE * ppu), int(BAND * ppu)
    im = Image.new("RGBA", (w * 3, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    at = lambda x, y: (x * w, y * h)  # noqa: E731
    stem, th = "#A9A24E", int(0.050 * h)

    def leaf(x, y, dx, dy, half, col):
        a, b = np.array(at(x, y)), np.array(at(x + dx, y + dy))
        n = unit(np.array([-(b - a)[1], (b - a)[0]])) * half * h
        c = a * 0.55 + b * 0.45
        d.polygon([tuple(a), tuple(c + n), tuple(b), tuple(c - n)], fill=col)
    for k in range(3):
        xs = np.linspace(k, k + 1, 60)
        d.line([at(x, 0.36 + 0.07 * math.sin(x * 4 * math.pi)) for x in xs], fill=stem, width=th)
        for x0, top, kind in ((0.12, 0.80, "yarrow"), (0.38, 0.84, "wheat"), (0.62, 0.80, "poppy"), (0.87, 0.80, "corn")):
            x = k + x0
            y = 0.36 + 0.07 * math.sin(x * 4 * math.pi)
            d.line([at(x - 0.03, y), at(x, 0.52), at(x, top - 0.05)], fill=stem, width=th)
            for s in (-1, 1):
                leaf(x, 0.40, 0.085 * s, 0.17, 0.062, "#8FA05A" if s < 0 else "#7C8E4A")
            leaf(x + 0.09, 0.34, 0.07, -0.15, 0.055, "#8FA05A")
            if kind == "yarrow":
                for i in range(5):
                    q = (i - 2) / 2
                    px, py = at(x + 0.060 * q, top - 0.05 * q * q)
                    d.line([at(x, 0.56), (px, py)], fill=stem, width=th // 2)
                    d.ellipse((px - 0.085 * h, py - 0.075 * h, px + 0.085 * h, py + 0.075 * h), fill="#E3D6A6" if i % 2 else "#CBB165")
            elif kind == "wheat":
                for i in range(4):
                    for s in (-1, 1):
                        leaf(x, 0.50 + i * 0.09, 0.040 * s, 0.13, 0.045, "#D2A84C")
                leaf(x, 0.80, 0, 0.14, 0.05, "#D2A84C")
            elif kind == "poppy":
                d.pieslice((*at(x - 0.075, top - 0.27), *at(x + 0.075, top + 0.21)), 180, 360, fill="#8E3324")
                a, b = at(x - 0.075, top - 0.28), at(x + 0.075, top + 0.10)
                d.pieslice((*a, *b), 0, 180, fill="#B94A32")
                d.ellipse((*at(x - 0.018, top - 0.10), *at(x + 0.018, top + 0.02)), fill="#2A1E1A")
            else:
                for i in range(-2, 3):
                    a = math.radians(i * 31)
                    leaf(x, top - 0.10, 0.080 * math.sin(a), 0.22 * math.cos(a), 0.050, "#7C8FD0" if i % 2 else "#5E70B4")
                d.ellipse((*at(x - 0.024, top - 0.20), *at(x + 0.024, top - 0.03)), fill="#6E7A44")
    return np.asarray(im.crop((w, 0, 2 * w, h)), np.float32) / 255


TILES = {}


def lay_border(cv, d, s, band=BAND, dark=WOOL_D, on=1.0, cords=True):
    """Lays the border: `d` the distance from the free edge, `s` the way along it, in real studs on the cloth."""
    if not TILES:
        TILES["t"] = border_tile()
    T = TILES["t"]
    h, w = T.shape[:2]
    y, x = d / band, np.modf(s / (TILE * band / BAND) + 50)[0]
    col = T[np.clip((y * h).astype(int), 0, h - 1), np.clip((x * w).astype(int), 0, w - 1)]
    # (sampled over a pixel's width: no jagged threads)
    for oy, ox in ((0.02, 0.0), (0.0, 0.007), (0.02, 0.007)):
        col = col + T[np.clip(((y + oy) * h).astype(int), 0, h - 1), np.clip(((x + ox) * w).astype(int), 0, w - 1)]
    col = col / 4
    n = noise(cv, 0.014, 61)
    k = (1 - smooth(band - 0.004, band + 0.004, d)) * (d > -0.03) * on
    cv.img = L.mix(cv.img, dark, k * 0.88)
    a = col[..., 3] * k * (y > 0.02) * (y < 0.98)
    rgb = col[..., :3] / np.maximum(col[..., 3:], 1e-3)
    st = 0.84 + 0.20 * np.sin((s + d * 0.8) / 0.013 * math.pi) + 0.16 * n  # the lie of the stitches
    cv.img = cv.img * (1 - a[..., None]) + np.clip(rgb * st[..., None], 0, 1) * a[..., None]
    cv.hgt = cv.hgt + 1.0 * a
    if cords:
        for o in (0.030, band - 0.008):
            c = np.exp(-((d - o) / 0.011) ** 2) * on
            tw = 0.75 + 0.35 * np.sin((s + d) / 0.022 * 2 * math.pi)
            cv.img = L.mix(cv.img, STRAW, np.clip(c * 1.1, 0, 1) * tw)
            cv.hgt = cv.hgt + 0.9 * c


class ClothMap:
    """True lengths on a cloth piece: for every atlas pixel the distance from an edge and the way along it, in studs, read off the
    piece's own points."""

    def __init__(self, p, level=False):
        A = np.array([[L.br(np.array(tuple(q))[None])[0] for q in row] for row in p.rows])
        z = np.zeros
        self.v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=-1), 0)[:, A.shape[1] // 2]]) if level else None
        dn = np.vstack([z((1, A.shape[1])), np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=-1), 0)])
        ac = np.hstack([z((A.shape[0], 1)), np.cumsum(np.linalg.norm(np.diff(A, axis=1), axis=-1), 1)])
        self.vv = dn / dn[-1:] if self.v is None else np.repeat((self.v / self.v[-1])[:, None], A.shape[1], 1)
        self.up, self.top = dn, dn[-1:] - dn  # from row 0; to the last row
        self.left, self.right = ac, ac[:, -1:] - ac
        self.R, self.C = A.shape[:2]

    def read(self, cv, F):
        """F (rows x columns) at every pixel."""
        x = np.clip(cv.U, 0, 1) * (self.C - 1)
        i = np.clip(x.astype(int), 0, self.C - 2)
        t = x - i
        cols = np.stack([np.interp(cv.V[:, 0], self.vv[:, c], F[:, c]) for c in range(self.C)], 1)
        r = np.arange(cv.U.shape[0])[:, None]
        return cols[r, i] * (1 - t) + cols[r, i + 1] * t


MAPS = {}


def lay_green(cv, seed=1):
    """Hand-dyed wool: uneven bath, a paler nap where it is rubbed, twill."""
    n, m, q = noise(cv, 0.24, seed), noise(cv, 0.06, seed + 1), noise(cv, 0.016, seed + 2)
    cv.img = L.mix(cv.img, "#6F7F47", smooth(0.45, 0.80, n + 0.2 * m) * 0.55)
    cv.img = L.mix(cv.img, "#37492B", (1 - smooth(0.20, 0.48, n + 0.2 * m)) * 0.60)
    tw = np.sin((cv.su + cv.sv) / 0.020 * math.pi)
    cv.mul(0.92 + 0.025 * tw + 0.16 * q)
    cv.hgt = cv.hgt + 0.08 * tw + 0.35 * q


def lay_saddlecloth(sd):
    def f(cv):
        lay_green(cv, 21 + sd)
        M = MAPS.get(("rug", sd))
        if M is None or cv.H < 0.9:
            cv.mul(np.full(cv.U.shape, 0.75))
            return
        d = M.read(cv, M.up)
        s = M.read(cv, np.repeat(M.left[:1], M.R, 0))
        f_, b_ = M.read(cv, np.repeat(M.left[:1], M.R, 0)), M.read(cv, np.repeat(M.right[:1], M.R, 0))
        lay_border(cv, d, s)
        e = np.exp(-((d - BAND - 0.055) / 0.010) ** 2)
        cv.img = L.mix(cv.img, STRAW, e * 0.7)
        cv.mul(1 - 0.25 * np.exp(-np.minimum(f_, b_) / 0.05))
    return f


def lay_croupcloth(cv):
    lay_green(cv, 31)
    M = MAPS["rugc"]
    r, le, ri = M.read(cv, M.top), M.read(cv, M.left), M.read(cv, M.right)
    side = np.minimum(le, ri)
    d = np.minimum(r, side)
    s = np.where(r < side, le, M.read(cv, M.up))
    lay_border(cv, d - 0.03, s)
    cv.img = L.mix(cv.img, STRAW, np.exp(-((d - 0.03 - BAND - 0.055) / 0.010) ** 2) * 0.7)


def lay_bandwork(cv):
    """The brow band: the same plants on a narrow strip."""
    lay_border(cv, cv.sv - 0.02, cv.su, band=max(cv.H - 0.04, 0.05), cords=False)
    for y in (0.10, 0.90):
        cv.img = L.mix(cv.img, STRAW, np.exp(-((cv.V - y) / 0.05) ** 2) * 0.9)


# ---------------------------------------------------------------------------------------------------------- plants
def lay_foliage(seed=1, count=300, size=0.085, cols=(LEAF_D, "#435530", LEAF, "#677A40", "#74835A")):
    """A mass of small leaves, the lower ones dark, the upper pale with a midrib."""
    def f(cv):
        r = np.random.default_rng(seed)
        q = 3
        im = Image.new("RGB", (cv.w * q, cv.h * q), LEAF_D)
        ht = Image.new("L", (cv.w * q, cv.h * q), 0)
        d, g = ImageDraw.Draw(im), ImageDraw.Draw(ht)
        n = int(count * max(cv.W * cv.H, 0.05))
        for i in range(n):
            t = i / n
            c = P.hexf(cols[min(int((t * 0.75 + r.uniform(0, 0.35)) * len(cols)), len(cols) - 1)]) * r.uniform(0.82, 1.12)
            x, y, a = r.uniform(0, cv.w * q), r.uniform(0, cv.h * q), r.uniform(0, 2 * math.pi)
            ln = size * r.uniform(0.7, 1.3) * cv.ppu * q
            u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
            p = np.array([x, y])
            for w in (-cv.w * q, 0, cv.w * q):  # (closed round the stalk)
                o = p + [w, 0]
                half = ln * 0.24
                pts = [o - u * ln / 2, o - u * ln * 0.1 + v * half, o + u * ln / 2, o - u * ln * 0.1 - v * half]
                dk = tuple(int(255 * k) for k in np.clip(c * 0.45, 0, 1))
                d.polygon([tuple(z + [0, 0.010 * cv.ppu * q]) for z in pts], fill=dk)
                d.polygon([tuple(z) for z in pts], fill=tuple(int(255 * k) for k in np.clip(c, 0, 1)))
                d.polygon([tuple(pts[0]), tuple(pts[1]), tuple(pts[2])], fill=tuple(int(255 * k) for k in np.clip(c * 1.18, 0, 1)))
                g.polygon([tuple(z) for z in pts], fill=int(60 + 190 * t))
        cv.img = np.asarray(im.resize((cv.w, cv.h), Image.BOX), np.float32) / 255
        cv.hgt = cv.hgt + np.asarray(ht.resize((cv.w, cv.h), Image.BOX), np.float32) / 255 * 0.9
    return f


# The heads are lathe grids: U goes round, V 0 = the outer edge, 1 = the middle.
def lay_umbel(pale, mid, dark):
    """A flat head of small round florets in rings, each with its own light and shade, green between them at the rim."""
    def f(cv):
        r = np.random.default_rng(8)
        y = cv.V * 5.5
        i = np.floor(y)
        n = np.maximum(6, np.round(27 * (1 - (i + 0.2) / 6.0)))
        u = cv.U * n + 0.5 * (i % 2)
        x = u - np.floor(u) - 0.5
        q = np.hypot(x / 0.52, (y - i - 0.5) / 0.54)
        tone = r.uniform(0, 1, 512)[(np.floor(u) % n + i * 31).astype(int) % 512]
        cv.img = np.broadcast_to(P.hexf(dark), cv.img.shape).copy()
        k = 1 - smooth(0.72, 1.0, q)
        cv.img = L.mix(cv.img, mid, k)
        cv.img = L.mix(cv.img, pale, k * (1 - smooth(0.25, 0.85, np.hypot(x / 0.52 + 0.12, (y - i - 0.62) / 0.5))) * (0.55 + 0.45 * tone))
        cv.mul(0.84 + 0.20 * tone)
        cv.img = L.mix(cv.img, LEAF_D, (1 - smooth(0.0, 0.08, cv.V)) * 0.6)
        cv.hgt = cv.hgt + 1.0 * np.sqrt(np.clip(1 - q * q, 0, 1))
    return f


def lay_petals(n, col, pale, dark, heart, streak=0.5, core=0.72, cut=0.10):
    """Petals side by side with dark seams, streaked from the heart outward."""
    def f(cv):
        t = np.modf(cv.U * n + 0.5)[0] - 0.5
        m = noise(cv, 0.02, 5)
        i = np.floor(cv.U * n + 0.5) % n
        cv.img = np.broadcast_to(P.hexf(col), cv.img.shape).copy()
        cv.img = L.mix(cv.img, pale, smooth(0.42, 0.02, cv.V) * (0.55 + 0.25 * m) + 0.12 * (i % 2))
        cv.mul(1 - streak * 0.35 * (0.5 + 0.5 * np.sin(cv.U * n * 7 * 2 * math.pi)) * (0.4 + 0.6 * cv.V))
        cv.img = L.mix(cv.img, dark, np.exp(-((np.abs(t) - 0.5) / cut) ** 2) * 0.80)
        cv.img = L.mix(cv.img, dark, smooth(core - 0.30, core, cv.V) * 0.85)
        cv.img = L.mix(cv.img, heart, smooth(core + 0.06, core + 0.12, cv.V))
        cv.hgt = cv.hgt + 0.8 * np.cos(t * math.pi) + 0.8 * smooth(core, core + 0.1, cv.V)
    return f


def lay_spike(col, pale, stem):
    """An ear of lavender or sage: rings of small lipped blossoms with dark gaps. (V 0 = the stalk.)"""
    def f(cv):
        y = cv.V * 7
        i = np.floor(y)
        x = np.modf(cv.U * 4 + 0.5 * (i % 2))[0] - 0.5
        q = np.hypot(x / 0.48, (y - i - 0.5) / 0.52)
        cv.img = np.broadcast_to(P.hexf("#54466E"), cv.img.shape).copy()
        cv.img = L.mix(cv.img, col, 1 - smooth(0.70, 1.0, q))
        cv.img = L.mix(cv.img, pale, (1 - smooth(0.20, 0.65, np.hypot(x / 0.48, (y - i - 0.70) / 0.4))) * 0.75)
        cv.img = L.mix(cv.img, stem, 1 - smooth(0.10, 0.16, cv.V))
        cv.hgt = cv.hgt + 1.2 * (1 - q).clip(0, 1)
    return f


def lay_ear(cv):
    """An ear of ripe wheat."""
    y = cv.V * 6
    i = np.floor(y)
    x = np.modf(cv.U * 3 + 0.5 * (i % 2))[0] - 0.5
    q = np.abs(x) / 0.46 + np.abs(y - i - 0.45) / 0.75
    cv.img = L.mix(np.broadcast_to(P.hexf("#6E5426"), cv.img.shape).copy(), "#CDA653", 1 - smooth(0.7, 1.0, q))
    cv.img = L.mix(cv.img, "#E6CB82", (1 - smooth(0.1, 0.5, q)) * 0.7)
    cv.img = L.mix(cv.img, "#8C8A48", 1 - smooth(0.08, 0.14, cv.V))
    cv.hgt = cv.hgt + 1.2 * (1 - q).clip(0, 1)


def lay_leafrib(cv):
    t = np.abs(np.modf(cv.U * 3 + 0.5)[0] - 0.5)
    cv.mul(0.72 + 0.45 * cv.V + 0.12 * noise(cv, 0.03, 4))
    cv.img = L.mix(cv.img, SAGE, np.exp(-(t / 0.08) ** 2) * 0.6)


def lay_wicker(rows=0.052, stake=0.115, seed=3):
    """Wicker: withies pressed in front of one stake and behind the next, every row the other way; peeled and unpeeled, a few broken."""
    def f(cv):
        r = np.random.default_rng(seed)
        n = max(6, 2 * int(round(cv.W / stake / 2)))
        y = cv.sv / rows
        i = np.floor(y).astype(int)
        x = cv.U * n
        ph = np.where(i % 2 == 0, 0.0, 1.0)
        over = 0.5 + 0.5 * np.cos((x + ph) * math.pi)  # 1 in front of a stake, 0 behind the next
        body = np.sqrt(np.clip(1 - ((y - i - 0.5) / 0.5) ** 2, 0, 1))
        tone = r.uniform(0.72, 1.18, 400)[(i * 7 + np.floor((x + ph) / 2).astype(int) * 3) % 400]
        cv.img = np.broadcast_to(P.hexf(WICKER), cv.img.shape).copy()
        bark = r.uniform(0, 1, 200)[i % 200] < 0.22
        cv.img = L.mix(cv.img, "#5B3A22", bark * 0.75)
        cv.mul(tone * (0.40 + 0.68 * body) * (0.56 + 0.56 * over ** 0.7))
        grain = np.sin(x * 9 + i * 2.3) * 0.05
        cv.mul(1 + grain)
        cv.img = L.mix(cv.img, "#D2A66A", np.clip(body - 0.72, 0, 1) * over * 1.5 * (1 - bark * 0.7))
        cv.img = L.mix(cv.img, "#4E5234", smooth(0.5, 0.0, cv.V) * np.clip(noise(cv, 0.12, 9), 0, 1) * 0.40)  # damp from the grass
        cv.hgt = cv.hgt + 1.6 * body * over + 0.4 * body
    return f


def lay_braid(cv):
    """The plaited rim. (U round the roll, V along it.)"""
    a = np.modf(cv.V * cv.H / 0.11 + cv.U * 1.0 + 50)[0]
    b = np.sin(math.pi * a) ** 0.6
    cv.mul(0.40 + 0.80 * b + 0.10 * noise(cv, 0.02, 3))
    cv.img = L.mix(cv.img, "#D8B078", np.clip(b - 0.75, 0, 1) * 1.6)
    cv.hgt = cv.hgt + 1.5 * b


def lay_ribbon(edge):
    """Woven ribbon: a fine rib across, a paler thread along both edges, creases."""
    def f(cv):
        x = np.modf(cv.U * 3)[0]
        cv.mul(0.88 + 0.22 * noise(cv, 0.06, 7))
        cv.img = L.mix(cv.img, edge, np.exp(-((np.minimum(x, 1 - x) - 0.10) / 0.055) ** 2) * (cv.U < 0.34) * 0.9)
        cv.hgt = cv.hgt + 0.4 * noise(cv, 0.05, 8)
    return f


def lay_hem(cv):
    """A felt leaf of the hem: a paler cut edge, a stitched midrib. (V 0 = the point.)"""
    x = np.abs(cv.U - 0.5) * 2
    cv.mul(0.80 + 0.35 * cv.V + 0.12 * noise(cv, 0.03, 6))
    cv.img = L.mix(cv.img, STRAW, np.exp(-(x / 0.09) ** 2) * 0.75)
    cv.img = L.mix(cv.img, "#737D4C", smooth(0.80, 0.95, x) * 0.5)
    cv.hgt = cv.hgt + np.exp(-(x / 0.12) ** 2)


# the sheaf tooled in the flaps: a poppy head, an ear of wheat and a yarrow, tied (x 0..1 toward the head, y 0..1 up)
def sheaf(d, at):
    def fill(*q):
        d.polygon([at(*p) for p in q], fill=255)

    def oval(x, y, a, b):
        p, q = at(x - a, y + b), at(x + a, y - b)
        d.ellipse((min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])), fill=255)

    def leaf(x, y, dx, dy, half):
        n = unit(np.array([-dy, dx])) * half
        c = np.array([x + dx * 0.45, y + dy * 0.45])
        fill((x, y), tuple(c + n), (x + dx, y + dy), tuple(c - n))
    w = int(0.030 * at.s)
    for q in (((0.36, 0.0), (0.47, 0.26), (0.20, 0.72)), ((0.50, 0.0), (0.50, 0.26), (0.53, 0.60)), ((0.64, 0.0), (0.53, 0.26), (0.82, 0.70))):
        d.line([at(*p) for p in q], fill=255, width=w, joint="curve")
    fill((0.40, 0.20), (0.60, 0.20), (0.585, 0.30), (0.415, 0.30))
    for i in range(5):
        for s in (-1, 1):
            leaf(0.53 + i * 0.004, 0.52 + i * 0.085, 0.085 * s, 0.115, 0.034)
    leaf(0.55, 0.90, 0.0, 0.13, 0.03)
    oval(0.19, 0.79, 0.085, 0.10)
    fill((0.09, 0.90), (0.29, 0.90), (0.25, 0.86), (0.13, 0.86))
    for i in range(5):
        q = (i - 2) / 2
        d.line([at(0.80, 0.62), at(0.84 + 0.14 * q, 0.80 - 0.06 * q * q)], fill=255, width=w // 2)
        oval(0.84 + 0.14 * q, 0.82 - 0.07 * q * q, 0.050, 0.050)
    for x, y, dx, dy in ((0.42, 0.34, -0.26, 0.10), (0.58, 0.36, 0.27, 0.08), (0.38, 0.12, -0.20, -0.02), (0.62, 0.12, 0.20, -0.02)):
        leaf(x, y, dx, dy, 0.045)


def sheaf_lines(d, at):
    w = int(0.012 * at.s)
    d.line([at(0.42, 0.25), at(0.58, 0.25)], fill=255, width=w)
    d.line([at(0.53, 0.52), at(0.55, 0.96)], fill=255, width=w)
    for x in (0.15, 0.19, 0.23):
        d.line([at(x, 0.71), at(x, 0.86)], fill=255, width=w // 2)


def styles():
    st = base_styles(WOOL, WOOL_D, motif=lambda front: lay_tooled(front, sheaf, sheaf_lines, box=(-0.29, 0.22, 0.09, 0.74),
                                                                  raised="#94673A", ground="#2A1A0F"))
    hide = "#5C3B22"
    for k in ("flap-1", "flap1", "flap", "knee", "leathers"):
        st[k]["col"] = hide
    st["seat"]["col"], st["padded"]["col"] = "#6A472B", "#5A3C26"
    st["cantle"] = leather("#5C3B22", 31, layers=[lay_tooled(1, sheaf, sheaf_lines, box=(-0.11, 0.11, 0.16, 0.90), raised="#9A6C3E", ground="#2A1A0F"),
                                                  lay_light_rim(0.06, "#A07A4C")], stitch=False, rub=0.2)
    st["pommel"] = leather("#5C3B22", 32, layers=[lay_light_rim(0.06, "#A07A4C")], stitch=False, rub=0.3)
    st["stirrup"] = steel(20, dents=2, wear=8, col="#5A5044", layers=[lay_rust(4)])
    for sd in (-1, 1):
        st["rug%d" % sd] = cloth(WOOL, [lay_saddlecloth(sd), lay_road_dust(0.22), ZL.lay_wear(0.16, 0.12)])
    st["rug"] = cloth(WOOL_D, [lambda cv: lay_green(cv, 3)])
    st["rugc"] = cloth(WOOL, [lay_croupcloth, lay_road_dust(0.08, side=True), ZL.lay_wear(0.12, 0.10)])
    for k, c in (("hem0", "#435230"), ("hem1", "#596533")):
        st[k] = cloth(c, [lay_hem], weave=0.05, fold_amount=0.0)
    plain = dict(weave=0.0, fold_amount=0.0, mottle=0.0, slub=0.0)
    st["core"] = cloth(LEAF, [lay_foliage(3, count=460, size=0.075)], **plain)
    st["heap"] = cloth(LEAF, [lay_foliage(5, size=0.10)], **plain)
    st["yarrow"] = cloth(LINEN, [lay_umbel("#EDE4C4", "#CFC092", "#777548")], **plain)
    st["tansy"] = cloth(STRAW, [lay_umbel("#DDB04A", "#B58229", "#66521D")], **plain)
    st["poppy"] = cloth(POPPY, [lay_petals(4, POPPY, "#B2482F", "#3E120C", "#4E5434", core=0.76)], **plain)
    st["corn"] = cloth(CORN, [lay_petals(12, CORN, "#7E8FC8", "#262B56", "#553A62", core=0.70, cut=0.16)], **plain)
    st["heath"] = cloth(HEATH, [lay_spike("#8468A8", "#B49CCB", "#66753E")], **plain)
    st["ear"] = cloth(STRAW, [lay_ear], **plain)
    st["leaf"] = cloth("#66803C", [lay_leafrib], **plain)
    st["sage"] = cloth("#839267", [lay_leafrib], **plain)
    st["stalk"] = cloth("#7C7A44", [], **plain)
    st["wicker"] = cloth(WICKER, [lay_wicker()], **plain)
    st["braid"] = cloth("#A87C48", [lay_braid], **plain)
    st["ribbon"] = cloth("#8A332A", [lay_ribbon("#BFA068")], **plain)
    st["ribbon2"] = cloth("#CDB678", [lay_ribbon("#8C5A34")], **plain)
    st["band"] = cloth(WOOL_D, [lay_bandwork], fold_amount=0.0)
    st["breast"] = leather("#4F321E", 12, layers=[lay_light_rim(0.045, "#94714C"), L.lay_stitches((0.062,), seed=3)], stitch=False, rub=0.25)
    st["boss"] = dict(kind="brass", col="#B08E4C", patina=0.40)
    st["blade"] = steel(41, dents=1, wear=14, col="#7C8084", layers=[lay_rust(9, 0.3)])
    st["linen"] = cloth("#B9AB86", [ZL.lay_wear(0.2, 0.2)], weave=0.10, weave_period=0.026, fold_amount=0.5)
    return st


# kind -> (weight in the mix, size)
KINDS = {"yarrow": 0.155, "tansy": 0.125, "poppy": 0.140, "corn": 0.120}


class Meadow(Merchant):
    CANTLE, POMMEL, BOW_SLOT = (3.90, 0.52, 7), (3.94, 0.42, 10), "hide"

    # ------------------------------------------------------------------------------------------------ plants
    def frame(self, n, turn=0.0):
        n = unit(n)
        a = unit(np.cross(n, V(0.31, 0.2, 0.93)))
        b = np.cross(n, a)
        return n, a * math.cos(turn) + b * math.sin(turn), b * math.cos(turn) - a * math.sin(turn)

    def head(self, kind, p, n, r, bind, part):
        """One solid flower head at p, facing n."""
        self.count = getattr(self, "count", 0) + 1
        rg = self.rg
        n, a, b = self.frame(n + rg.uniform(-0.18, 0.18, 3), rg.uniform(0, 6.28))
        if kind in ("yarrow", "tansy"):
            m = 8
            prof = ((-0.06, 1.0), (0.34, 0.66), (0.47, 0.05))
            wave = [0.11, 0.07, 0.0]
        elif kind == "poppy":
            m = 8
            prof = ((0.24, 1.0), (0.08, 0.46), (0.22, 0.05))
            wave = [0.0, 0.0, 0.0]
        else:
            m = 12
            prof = ((0.12, 1.0), (0.36, 0.06))
            wave = [0.0, 0.0]
        rows = []
        for j, (h, q) in enumerate(prof):  # (no cap: its fan would smear one row of the picture over the middle)
            row = []
            for i in range(m):
                t = 2 * math.pi * i / m
                qq, hh = q, h
                if kind == "corn" and j == 0:
                    qq, hh = (1.04, 0.15) if i % 2 else (0.76, 0.03)
                elif kind == "poppy" and j == 0:  # two petals over, two under
                    hh = 0.36 if i % 4 < 2 else 0.12
                elif wave[j]:
                    qq = q * (1 + wave[j] * (1 if i % 2 else -1) * 0.8)
                    hh = h - wave[j] * (0.5 if i % 2 else -0.5)
                row.append(p + n * hh * r + (a * math.cos(t) + b * math.sin(t)) * qq * r)
            rows.append(row)
        self.st.grid(f"head{self.count}", np.array(rows), "felt", kind, bind, part, closed=True, uv="norm", inside=p - n * 4 * r, share=kind, dens=2.6)
        self.st.pieces[-1].soft = True

    def spike(self, kind, p, d, ln, bind, part, r=0.042):
        """An ear on a stalk: four sides, thickest below its middle."""
        self.count = getattr(self, "count", 0) + 1
        d, a, b = self.frame(d, self.rg.uniform(0, 6.28))
        rows = [[p + d * ln * h + (a * math.cos(t) + b * math.sin(t)) * q * r for t in np.linspace(0, 2 * math.pi, 4)[:-1]]
                for h, q in ((0.0, 0.45), (0.28, 1.12), (0.70, 0.90))]
        self.st.grid(f"ear{self.count}", np.array(rows), "felt", kind, bind, part, closed=True, uv="norm", inside=p + d * ln * 0.4, share=kind,
                     caps=(None, p + d * ln), dens=2.2)
        self.st.pieces[-1].soft = True

    def leaf(self, kind, p, d, n, ln, w, bind, part):
        """A thick bent leaf, three-sided."""
        self.count = getattr(self, "count", 0) + 1
        d = unit(d)
        n = unit(n - d * (n @ d))
        x = np.cross(d, n)
        rows = []
        for h, q, up in ((0.0, 0.30, 0.0), (0.45, 1.0, 0.10), (0.80, 0.55, 0.08)):
            c = p + d * ln * h + n * ln * up
            rows.append([c + x * w * q, c + n * w * 0.35 * q, c - x * w * q])
        self.st.grid(f"leaf{self.count}", np.array(rows)[:, ::-1], "felt", kind, bind, part, closed=True, uv="norm",
                     inside=np.array(rows).mean((0, 1)), share=kind, caps=(None, p + d * ln - n * ln * 0.02), dens=1.6)

    def scatter(self, pts, nrm, size, want, kinds, seeds, gap=0.82):
        """Heads over a surface given by many points: clumps of one kind, no two closer than `gap` of their sizes."""
        rg = self.rg
        ks = [kinds[i % len(kinds)] for i in range(seeds)]
        far = [pts[rg.integers(len(pts))]]
        for _ in range(seeds - 1):
            far.append(pts[np.argmax(np.min([np.linalg.norm(pts - f, axis=1) for f in far], 0))])
        far = np.array(far)
        out = []
        for i in rg.permutation(len(pts)):
            k = ks[int(np.argmin(np.linalg.norm(far - pts[i], axis=1) + rg.uniform(0, 0.10, seeds)))]
            r = KINDS.get(k, 0.10) * size * rg.uniform(0.80, 1.18)
            if all(np.linalg.norm(pts[i] - p) > gap * (r + q) for p, _, q, _ in out):
                out.append((pts[i], nrm[i], r, k))
                if len(out) >= want:
                    break
        return out

    # ------------------------------------------------------------------------------------------------ the wreath
    def wreath(self):
        """A thick wreath laid over the withers and hung on the breast: rope of leaves, clumps of flower heads, ears of wheat and
        lavender that stand out of it."""
        st, m = self.st, self.st.m
        T, B = self.nk(0.50, 0.0)[0], self.ch(3.18, 0.0)[0]
        O, u = (T + B) / 2, unit(T - B)
        w = unit(np.cross(V(1, 0, 0), u))  # the way along the neck
        w = w * np.sign(-w[2])
        hair = L.BVHTree.FromPolygons([L.Vector(q) for q in m.pos.tolist()], L.face_mask(m, (m.vgroup != "tail") & ~self.rein & ~self.hidden).tolist())
        th = np.linspace(0, 2 * math.pi, 29)
        path, out = [], []
        for t in th[:-1]:
            d = u * math.cos(t) + V(1, 0, 0) * math.sin(t)
            rr = [hair.ray_cast(L.Vector((O + w * o + d * 2.4).tolist()), L.Vector((-d).tolist()), 2.4)[3] or 2.0 for o in (-0.12, 0, 0.12)]
            path.append(O + d * (2.4 - min(rr)))
            out.append(d)
        path, out = np.array(path), np.array(out)
        rad = 0.150 + 0.075 * (0.5 - 0.5 * np.cos(th[:-1])) + 0.01 * np.sin(th[:-1]) ** 2
        r0 = np.einsum("ij,ij->i", path - O, out)
        k = np.array([0.25, 0.5, 0.25])
        for _ in range(2):  # round it off, never into the coat
            r0 = np.maximum(r0, np.convolve(np.pad(r0, 1, mode="wrap"), k, "valid"))
        path = O + out * (r0 + rad * 0.62)[:, None]
        path += w * (0.25 * np.sin(th[:-1]) ** 2)[:, None]  # its sides forward, clear of the rider's toes
        n = len(path)
        self.wreath_path = path
        ring = np.linspace(0, 2 * math.pi, 7)[:-1]
        lump = 1 + 0.10 * np.sin(np.arange(n) * 2.1)
        rows = np.array([[path[i] + (out[i] * math.cos(a) * 0.92 + w * math.sin(a)) * rad[i] * lump[i] * 0.88 for a in ring] for i in range(n)])
        rows = np.concatenate([rows, rows[:1]])
        bind = L.surface_bind(st, self.neck_skin | self.chest_skin, 14)
        for q in range(4):
            st.grid(f"wreath{q}", rows[q * 7:q * 7 + 8], "felt", "core", bind, "Wieniec", closed=True, uv="norm", share="core", dens=1.35, inside=path[q * 7 + 3])
            st.pieces[-1].tube_path = [L.vec(p) for p in [*path, path[0]][q * 7:q * 7 + 8]]
        # candidate spots over its outer half
        rg = self.rg
        i = rg.uniform(0, n, 1400)
        a = rg.uniform(-2.0, 2.0, 1400)
        at = lambda A: (A[i.astype(int) % n].T * (1 - i % 1) + A[(i.astype(int) + 1) % n].T * (i % 1)).T  # noqa: E731
        nn = unit(at(out) * np.cos(a)[:, None] * 0.92 + w * np.sin(a)[:, None])
        pts = at(path) + nn * (at(rad) * 0.86)[:, None]
        # nothing where the rider's boot and shin are (README, rule 9)
        tip = pts + nn * 0.12
        free = ~((np.abs(tip[:, 0]) > 0.40) & (tip[:, 1] > 2.6) & (tip[:, 1] < 4.35) & (tip[:, 2] > np.where(tip[:, 1] < 3.4, -1.95, -2.03)))
        free &= ~((np.abs(tip[:, 0]) > 0.42) & (tip[:, 1] >= 4.1) & (tip[:, 1] < 4.8) & (tip[:, 2] > -1.78))  # (his thigh)
        i, a, pts, nn = i[free], a[free], pts[free], nn[free]
        small = 0.80 + 0.32 * (0.5 - 0.5 * np.cos(at(th[:-1])))  # smaller over the withers, where the rider's hands are
        heads = self.scatter(pts, nn, 1.12, 56, ("yarrow", "poppy", "corn", "tansy", "corn", "yarrow", "poppy"), 15, gap=0.76)
        for p, q, r, kd in heads:
            j = int(np.argmin(np.linalg.norm(pts - p, axis=1)))
            self.head(kd, p, q, r * small[j], self.rigid(p, self.neck_skin | self.chest_skin), "Kwiaty")
        for j in range(16):  # leaves and lavender lying back along the wreath
            z = int(rg.integers(len(pts)))
            t = unit(np.cross(out[int(i[z]) % n], w)) * rg.choice([-1, 1])
            if (pts[z] + t * 0.25)[2] > -1.85 and abs(pts[z][0]) > 0.35:
                t = -t  # (its point the way that leaves the toes free)
            b = self.rigid(pts[z], self.neck_skin | self.chest_skin)
            if j % 3 == 0:
                self.spike("heath" if j % 2 else "ear", pts[z], unit(t * 0.8 + nn[z] * 0.55), 0.30, b, "Kwiaty", r=0.044)
            else:
                self.leaf("sage" if j % 4 == 1 else "leaf", pts[z] - nn[z] * 0.03, unit(t * 0.8 + nn[z] * 0.45), nn[z], 0.26, 0.062, b, "Kwiaty")

    # ------------------------------------------------------------------------------------------------ the panniers
    # per variant: rim height, foot height, half length along the horse, inner and outer |x| of the rim
    PAN = {"v1b": dict(rim=2.95, foot=2.05, hz=0.34, xi=1.02, xo=1.52), None: dict(rim=2.70, foot=1.93, hz=0.52, xi=0.98, xo=1.68)}
    PAN_Z = 1.00

    PAN_PROF = ((0, 0.70, -0.06), (0.05, 0.76, -0.06), (0.38, 0.93, -0.025), (0.70, 1.0, 0.0), (1.0, 0.95, 0.0))  # height, size, lean

    def pan_ring(self, y, k, dx=0.0):
        """The pannier's outline at height y: a rounded D, `k` of its full size."""
        g = self.PAN.get(VARIANT, self.PAN[None])
        t = np.linspace(0, 2 * math.pi, 15)[:-1]
        c, s = np.cos(t), np.sin(t)
        x = np.sign(c) * np.abs(c) ** np.where(c < 0, 0.45, 0.85) * (g["xo"] - g["xi"]) / 2 * k
        z = np.sign(s) * np.abs(s) ** 0.80 * g["hz"] * k
        return np.stack([(g["xi"] + g["xo"]) / 2 + dx + x, np.full(len(t), float(y)), self.PAN_Z + z], -1)

    def pan_x(self, zz, q):
        """How far out its wall stands at `zz` from its middle, `q` of its height."""
        P0 = np.array(self.PAN_PROF)
        r = self.pan_ring(0, np.interp(q, P0[:, 0], P0[:, 1]), np.interp(q, P0[:, 0], P0[:, 2]))
        r = r[r[:, 0] > np.median(r[:, 0]) - 0.05]
        r = r[np.argsort(r[:, 2])]
        return float(np.interp(zz + self.PAN_Z, r[:, 2], r[:, 0]))

    def pannier(self, sd):
        """A wide oval pannier: flat toward the flank, bellied outward, a plaited rim, a foot; heaped over the rim."""
        st, b, m = self.st, self.b_load, V(sd, 1, 1)
        g = self.PAN.get(VARIANT, self.PAN[None])
        cx, hx = (g["xi"] + g["xo"]) / 2, (g["xo"] - g["xi"]) / 2
        zc = self.PAN_Z
        ring = self.pan_ring
        h = g["rim"] - g["foot"]
        rows = [ring(g["foot"] + h * q, k, dx) for q, k, dx in self.PAN_PROF]
        inn = V(cx, g["foot"] + h * 0.5, zc)
        st.grid(f"pan{sd}", np.array(rows) * m, "felt", "wicker", b, "Kosze", closed=True, uv="norm", inside=inn * m, share="pan",
                caps=(V(cx - 0.06, g["foot"], zc) * m, None), dens=1.15)
        for nm, y, k, dx, q in (("rim", g["rim"] + 0.01, 0.97, 0.0, 0.052), ("foot", g["foot"] + 0.02, 0.72, -0.06, 0.036)):
            p = ring(y, k, dx) * m
            st.tube(f"pan{nm}{sd}", p, q, "felt", "braid", b, "Kosze", sides=4 if nm == "rim" else 3, closed_path=True, share="pan" + nm)
        # the heap
        top = 0.40 if VARIANT != "v1b" else 0.20
        cap = V(cx + 0.02, g["rim"] + top, zc)
        prof = ((0.0, 0.94), (0.45, 0.86), (0.80, 0.55))
        rows = np.array([ring(g["rim"] - 0.02 + top * q, k, 0.02 * q) for q, k in prof])
        st.grid(f"heap{sd}", rows * m, "felt", "heap", b, "Ziola", closed=True, uv="norm", inside=(inn - V(0, 1, 0)) * m, share="heap",
                caps=(None, cap * m), dens=1.1)
        rg = self.rg
        q, a = rg.uniform(0.0, 1.0, 900) ** 0.8, rg.uniform(0, 2 * math.pi, 900)
        k = np.interp(q, (0, 0.45, 0.80, 1), (0.98, 0.88, 0.57, 0.0))
        ca, sa = np.cos(a), np.sin(a)
        P0 = np.stack([cx + np.sign(ca) * np.abs(ca) ** np.where(ca < 0, 0.45, 0.85) * hx * k, g["rim"] + 0.01 + top * q, zc + np.sign(sa) * np.abs(sa) ** 0.8 * g["hz"] * k], -1)
        N0 = unit(np.stack([ca * k * 1.0, 0.35 + 0.9 * q, sa * k * 0.8], -1))
        ok = P0[:, 0] > g["xi"] + 0.04
        P0, N0 = P0[ok], N0[ok]
        kinds = ("yarrow", "corn", "poppy", "tansy", "yarrow") if sd > 0 else ("tansy", "poppy", "yarrow", "corn", "tansy")
        if VARIANT != "v1b":
            for p, n, r, kd in self.scatter(P0, N0, 1.12, 19, kinds, 7, gap=0.76):
                r = min(r, (1.79 - p[0]) / 1.02)
                self.head(kd, p * m, n * m, max(r, 0.07), b, "Ziola")
            for j in range(18):
                z = int(rg.integers(len(P0)))
                p, n = P0[z] - N0[z] * 0.05, unit(N0[z] + rg.uniform(-0.3, 0.3, 3) + V(0.10, 0.2, 0))
                ln = rg.uniform(0.28, 0.42)
                ln = min(ln, max(0.16, (1.78 - p[0]) / max(n[0], 0.05)))
                if j % 5 < 3:
                    self.spike("heath" if (j % 5 < 2) == (sd > 0) or j % 5 == 0 else "ear", p * m, n * m, ln, b, "Ziola", r=0.050)
                else:
                    self.leaf("sage" if j % 2 else "leaf", p * m, unit(n + V(0.2, -0.5, 0)) * m, n * m, ln * 0.95, 0.070, b, "Ziola")
        else:
            for p, n, r, kd in self.scatter(P0, N0, 1.0, 9, kinds, 4, gap=0.8):
                self.head(kd, p * m, n * m, min(r, (1.79 - p[0])), b, "Ziola")
            for j in range(30):  # a tall sheaf that fans out and back
                q = j / 29
                p = V(cx + rg.uniform(-0.15, 0.15), g["rim"] + 0.05, zc + rg.uniform(-0.15, 0.2))
                d = unit(V(rg.uniform(0.05, 0.75), 0.75, rg.uniform(-0.2, 0.95)))
                ln = min(rg.uniform(0.45, 0.85), (1.76 - p[0]) / max(d[0], 0.05) - 0.02)
                st.tube(f"st{sd}{j}", [p * m, (p + d * ln * 0.55) * m], 0.014, "felt", "stalk", b, "Ziola", sides=3, share="stalk", cap=False)
                self.spike("heath" if q < 0.6 else "ear", (p + d * ln * 0.5) * m, d * m, ln * 0.5, b, "Ziola", r=0.055)

    def harness(self):
        """What carries them: two broad straps over the croup, down the outside of each pannier and under its foot."""
        st = self.st
        g = self.PAN.get(VARIANT, self.PAN[None])
        load, soft = self.b_load, self.b_croup

        def bind(pos):
            k = smooth(0.55, 0.95, np.abs(pos[:, 0]))[:, None]
            return soft(pos) * (1 - k) + load(pos) * k
        bind.keep = self.croup_skin
        for i, z in enumerate((self.PAN_Z - 0.24, self.PAN_Z + 0.24)):
            t = np.linspace(-0.62, 0.62, 11)
            p, n = self.cr((z - 0.30) / 1.484, t, 0.085)
            p = p.copy()
            p[:, 2] = z
            e = np.array([[g["xi"] - 0.02, g["rim"] + 0.10, z]])
            P0 = np.concatenate([e * [-1, 1, 1], p[np.abs(p[:, 0]) < g["xi"] - 0.06], e])
            N0 = np.concatenate([[unit(V(-0.6, 0.8, 0))], n[np.abs(p[:, 0]) < g["xi"] - 0.06], [unit(V(0.6, 0.8, 0))]])
            rows = np.array([P0 - [0, 0, 0.062], P0 + [0, 0, 0.062]])
            st.plate(f"sling{i}", rows, "hide", "strap", bind, "Kosze", np.array([N0, N0]), thick=0.03, sides="tb", share="sling")
            for sd in (-1, 1):
                m = V(sd, 1, 1)
                q = np.array([V(self.pan_x(zz=z - self.PAN_Z, q=y) + o, g["foot"] + (g["rim"] - g["foot"]) * y, z) for y, o in (
                    (1.10, -0.05), (1.085, 0.045), (0.96, 0.080), (0.82, 0.024), (0.55, 0.020), (0.28, 0.022), (0.03, 0.044), (-0.045, -0.02))])
                rows = np.array([q - [0, 0, 0.058], q + [0, 0, 0.058]])
                N = L.grid_normals(rows, V(1, 0.1, 0))
                st.plate(f"panstrap{sd}{i}", (rows * m)[::sd], "hide", "strap", load, "Kosze", (N * m)[::sd], thick=0.022, sides="tb", share="panstrap")
                self.buckle(f"panb{sd}{i}", (q[4] + V(0.004, 0, 0)) * m, unit(np.cross(q[3] - q[5], V(0, 0, 1)) * V(1, 1, 0) * np.sign((q[3] - q[5])[1])) * m, unit(q[3] - q[5]) * m, 0.15, load, "Kosze")

    # ------------------------------------------------------------------------------------------------ ribbons
    def strip(self, path, nrm, half, bind, style="ribbon", ends=1.0):
        """A ribbon: flat, with a low ridge behind so that both sides exist."""
        self.count = getattr(self, "count", 0) + 1
        path, nrm = np.asarray(path, float), np.asarray(nrm, float)
        t = unit(np.gradient(path, axis=0))
        x = unit(np.cross(t, nrm))
        h = np.full(len(path), half)
        h[-1] *= ends
        rows = np.stack([path - x * h[:, None], path + x * h[:, None], path - unit(nrm) * 0.018], 1)
        p = self.st.grid(f"rib{self.count}", rows, "felt", style, bind, "Wstazki", closed=True, uv="norm", inside=path.mean(0), share=style, dens=1.3)
        p.tube_path = [L.vec(q) for q in path - unit(nrm) * 0.006]  # (its middle line: which way a side faces is read from it)
        return p

    def bow(self, p, n, up, s, bind, tails, style="ribbon"):
        """A tied bow: two loops, a knot, two tails that lie along `tails` (a function: way down, side -> point and normal)."""
        n = unit(n)
        up = unit(up - n * (up @ n))
        x = np.cross(up, n)
        for sd in (-1, 1):
            a = np.linspace(0, math.pi * 2, 5)
            path = [p + (x * sd * 0.95 * math.sin(q / 2) + up * (0.30 * math.sin(q) + 0.10 * math.sin(q / 2)) + n * (0.16 + 0.10 * math.sin(q / 2))) * s for q in a]
            self.strip(path, [n * math.cos(q) * 0.0 + up * math.cos(q / 2) + n * 0.6 + x * 0.01 for q in a], 0.20 * s, bind, style)
            q = np.linspace(0, 1, 4)
            pts, nn = zip(*[tails(y, sd) for y in q])
            self.strip(pts, nn, 0.17 * s, bind if tails.__name__ == "still" else tails.bind, style, ends=1.25)
        k = [[p + n * h * s + (x * math.cos(t) * 0.20 + up * math.sin(t) * 0.24) * s * q for t in np.linspace(0, 2 * math.pi, 7)[:-1]]
             for h, q in ((0.02, 0.8), (0.18, 1.0), (0.32, 0.6))]
        self.count += 1
        self.st.grid(f"knot{self.count}", np.array(k), "felt", style, bind, "Wstazki", closed=True, uv="norm", inside=p, share=style + "k",
                     caps=(None, p + n * 0.36 * s), dens=1.5)

    def ribbons(self):
        """Two bows a side tied into the mane, a ribbon wound round the tail with a big bow under the dock."""
        st, m = self.st, self.st.m
        P0 = m.pos
        mane = L.BVHTree.FromPolygons([L.Vector(q) for q in P0.tolist()], L.face_mask(m, self.mane | self.neck_skin).tolist())
        a, b = V(0, 3.62, -1.18), V(0, 5.02, -2.18)
        hold = self.neck_skin | self.mane
        for sd in (-1, 1):
            for i, s in enumerate((0.64, 0.88)):
                ang = math.radians(48 + 8 * i) * sd

                def on(ds, da, off, s=s, ang=ang):
                    o = a + (b - a) * (s + ds)
                    d = self.neck_up * math.cos(ang + da) + V(1, 0, 0) * math.sin(ang + da)
                    hit = mane.ray_cast(L.Vector((o + d * 2).tolist()), L.Vector((-d).tolist()), 2)
                    q = np.array(hit[0]) if hit[0] else o + d * 0.4
                    return q + d * off, d
                p, n = on(0, 0, 0.03)
                bind = self.rigid(p, hold)

                def still(y, side, on=on, sd=sd):
                    q, d = on(-0.06 * y + 0.045 * side * y, sd * 0.62 * y, 0.035 + 0.03 * math.sin(y * 7 + side))
                    return q, d
                self.bow(p, n, V(0, 1, 0), 0.24, bind, still, "ribbon2" if i else "ribbon")
        # the tail
        tail = m.vgroup == "tail"
        tb = L.BVHTree.FromPolygons([L.Vector(q) for q in P0.tolist()], L.face_mask(m, tail).tolist())
        # (the middle line of the hair itself, not of the bones)
        ys = np.linspace(3.0, 1.0, 11)
        mid = []
        for y in ys:
            q = P0[tail & (np.abs(P0[:, 1] - y) < 0.14)]
            mid.append([(q[:, 0].min() + q[:, 0].max()) / 2, y, (q[:, 2].min() + q[:, 2].max()) / 2])
        mid = np.array(mid)
        tbind = L.surface_bind(st, tail, 12)

        def round_(y, ang, off):
            c = np.array([np.interp(-y, -ys, mid[:, k]) for k in range(3)])
            d = V(math.sin(ang), 0, math.cos(ang))
            hit = tb.ray_cast(L.Vector((c + d * 1.2).tolist()), L.Vector((-d).tolist()), 1.2)
            r = (np.array(hit[0]) - c) @ d if hit[0] else 0.12
            return c + d * (min(max(r, 0.08), 0.34) + off), d
        for y0, y1, turns, sty in ((2.72, 1.55, 2.0, "ribbon"),):
            q = np.linspace(0, 1, 17)
            pts, nn = zip(*[round_(y0 + (y1 - y0) * k, k * turns * 2 * math.pi, 0.045 if turns > 0 else 0.058) for k in q])
            pts = np.array(pts)
            pts[1:-1] = pts[1:-1] * 0.5 + (pts[:-2] + pts[2:]) * 0.25 + np.array(nn)[1:-1] * 0.012
            self.strip(pts, nn, 0.042, tbind, sty)
        for y, s, sty in ((2.74, 0.32, "ribbon"), (1.55, 0.24, "ribbon2")):
            p, n = round_(y, 0.0, 0.05)

            def loose(k, side, y=y, s=s):
                return round_(y - k * s * 1.7, side * (0.25 + 0.55 * k), 0.055)
            loose.bind = tbind
            self.bow(p, n, V(0, 1, 0), s, L.point_bind(st, p, tail, 10), loose, sty)

    # ------------------------------------------------------------------------------------------------ the small things
    def front(self):
        """A plain breast collar under the wreath: leather, a brass boss in the middle and one at each shoulder; an embroidered
        brow band with a posy under one ear."""
        st = self.st
        a = np.linspace(-64, 64, 13)
        f = np.abs(a) / 80
        y = 2.66 + 0.98 * f ** 1.5
        rows, nn = zip(*[self.ch(y + d, a, o) for d, o in ((-0.075, 0.05), (0, 0.07), (0.075, 0.05))])
        st.plate("breast", np.array(rows), "hide", "breast", self.b_chest, "Napiersnik", np.array(nn), thick=0.045, dens=1.2)
        for q, s in ((-40, 0.085), (0, 0.125), (40, 0.085)):
            p, n = self.ch(2.66 + 0.98 * (abs(q) / 80) ** 1.5, q, 0.075)
            self.lathe(f"boss{q}", p, ((-0.02, s), (0.02, s), (0.035, s * 0.72), (0.02, s * 0.60), (0.045, s * 0.35)), "nail", "boss",
                       self.rigid(p, self.chest_skin), "Napiersnik", 6, axis=n, caps=(None, 0.055), inside=p - n * 3, share="boss", dens=1.6)
        ts = np.linspace(-0.86, 0.86, 11)
        rows, nn = zip(*[self.fc(s, ts, o) for s, o in ((0.79, 0.045), (0.87, 0.055), (0.95, 0.045))])
        st.plate("brow", np.array(rows), "felt", "band", self.b_head, "Naczolek", np.array(nn), thick=0.035, dens=1.8)
        for t, s, kd, r in ((0.52, 0.90, "poppy", 0.105), (0.74, 0.80, "yarrow", 0.095), (0.34, 0.84, "corn", 0.085)):
            p, n = self.fc(s, t, 0.075)
            self.head(kd, p, n, r, self.b_head, "Kwiaty")
        for t, s, kd in ((0.62, 0.72, "leaf"), (0.24, 0.92, "sage"), (0.88, 0.90, "leaf")):
            p, n = self.fc(s, t, 0.060)
            q = self.fc(s - 0.12, t + 0.10 * np.sign(t - 0.5), 0.09)[0]
            self.leaf(kd, p, q - p, n, 0.21, 0.052, self.b_head, "Kwiaty")

    def tassels(self, name, path, nrm, bind, part, step, ln=0.17, seed=0, out=None):
        """The hem is cut into felt leaves, two greens in turn, one lying a little over the next."""
        r = np.random.default_rng(60 + seed)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        k = max(2, int(round(s[-1] / 0.215)))
        w = s[-1] / k
        at = lambda x, A: np.array([np.interp(x, s, A[:, j]) for j in range(3)])  # noqa: E731
        for i in range(k):
            x = (i + 0.5) * w
            p, n = at(x, path), unit(at(x, nrm))
            t = unit(at(x + 0.04, path) - at(x - 0.04, path))
            d = np.cross(t, n)
            d = d * np.sign(d[1] * -1 if out is None else d @ np.array(out))
            h = 0.175 * r.uniform(0.88, 1.10)
            o = n * (0.010 + 0.012 * (i % 2))
            rows = [[p + o + d * h * v + t * w * 0.62 * q * u + n * 0.02 * v for u in (-1, 1)]
                    for v, q in ((1.0, 0.05), (0.55, 0.82), (-0.12, 1.0))]
            b = bind(p[None])
            self.st.grid(f"{name}{i}", np.array(rows), "felt", f"hem{i % 2}", lambda pos, b=b: np.repeat(b, len(pos), 0), part, uv="norm",
                         inside=p - n * 3, share=f"hem{i % 2}", dens=1.7)
            self.st.pieces[-1].turned = np.ones(6, bool)

    def bag(self, sd, bind):
        """A bunch of herbs hung head down to dry over the place where the cloth swells, under a leather keeper."""
        m, rg = V(sd, 1, 1), self.rg
        zz, y1 = -1.20, 2.66
        x = float(self.out(zz))
        keep = lambda pos: bind(np.repeat(np.array([[x * sd, 2.45, zz]]), len(pos), 0))  # noqa: E731
        p = V(x + 0.075, y1 - 0.09, zz)
        self.lathe(f"tie{sd}", p * m, ((-0.045, 0.060), (-0.035, 0.082), (0.035, 0.082), (0.045, 0.060)), "hide", "strap", keep, "Sakwa", 7, share="tie", dens=1.2)
        self.st.tube(f"stalks{sd}", [(p + V(-0.01, 0.10, 0)) * m, (p - V(0, 0.13, 0)) * m], lambda k: 0.062, "felt", "stalk", keep, "Sakwa", sides=5, share="stalks")
        for j in range(8):
            q = (j - 3.5) / 3.5
            d = unit(V(0.08 + 0.10 * (j % 2), -1, q * 0.62 + rg.uniform(-0.05, 0.05)))
            c = p + V(0.01, -0.08, 0.02 * q)
            if j % 3 == 2:
                self.leaf("sage", c * m, d * m, V(sd, 0, 0), 0.36, 0.07, keep, "Sakwa")
            else:
                self.spike("heath" if j % 2 else "ear", c * m, d * m, rg.uniform(0.36, 0.46) * (1 - 0.18 * abs(q)), keep, "Sakwa", r=0.050)

    def sickle(self):
        """The gatherer's sickle, tucked under the pannier straps on the left behind the saddle, and a linen pouch on the right."""
        p, n = self.cr(0.16, -0.60, 0.11)
        bb = self.rigid(p, self.croup_skin)
        up = unit(V(0, 1, 0) - n * n[1])
        x = np.cross(up, n)
        self.st.tube("sickleh", [p - up * 0.24, p - up * 0.10, p + up * 0.02], 0.034, "felt", "braid", bb, "Sprzet", sides=6, share="sickleh")
        a = np.linspace(-0.15, 3.5, 11)
        c = p + up * 0.02 + x * 0.17
        rows = np.array([[c + (-x * math.cos(t) + up * math.sin(t) * 1.15) * q + n * h for t in a]
                         for q, h in ((0.10, 0.010), (0.155, 0.022), (0.175, 0.0))])
        k = np.linspace(1, 0.15, 11)[None, :, None]
        rows = rows[2] + (rows - rows[2]) * k
        self.st.plate("sickle", rows, "blackiron", "blade", bb, "Sprzet", np.broadcast_to(n, rows.shape), thick=0.018, dens=1.5)
        p, n = self.cr(0.17, 0.64, 0.12)
        up = unit(V(0, 1, 0) - n * n[1])
        bb = self.rigid(p, self.croup_skin)
        self.lathe("pouch", p, ((-0.20, 0.06), (-0.17, 0.13), (-0.05, 0.165), (0.07, 0.115), (0.11, 0.055), (0.16, 0.095)), "felt", "linen", bb, "Sprzet", 7,
                   axis=up, caps=(-0.21, None), dens=1.2)
        self.lathe("pouchtie", p, ((0.085, 0.070), (0.10, 0.078), (0.13, 0.072)), "hide", "strap", bb, "Sprzet", 7, axis=up)

    def signature(self):
        self.rg = np.random.default_rng(14)
        p = self.st.m.pos
        self.b_load = L.point_bind(self.st, V(0, 3.6, 0.95), self.croup_skin & (np.abs(p[:, 0]) < 0.45), 60)
        self.croup_rug(0.72)
        self.front()
        self.harness()
        for sd in (-1, 1):
            self.pannier(sd)
        self.wreath()
        self.ribbons()
        self.sickle()

    def build(self):
        self.signature()
        self.saddle()
        for q in self.st.pieces:
            if q.part in ("Ziola", "Kosze"):  # no leaf past 3.6 studs across, however it was thrown
                x = np.array([z.x for row in q.rows for z in row] + [c.x for c in q.caps if c is not None])
                over = max(np.abs(x).max() - 1.79, 0) * np.sign(x[np.abs(x).argmax()])
                if over:
                    d = L.vec(V(over, 0, 0))
                    q.rows = [[z - d for z in row] for row in q.rows]
                    q.caps = tuple(None if c is None else c - d for c in q.caps)
            if q.name in ("rug-1", "rug1"):
                sd = int(q.name[3:])
                q.style = f"rug{sd}"
                MAPS["rug", sd] = ClothMap(q, level=True)
            elif q.name == "rugc":
                MAPS["rugc"] = ClothMap(q)
        return self.st


CLOSE = [("kosz z ziolami", 120, 24, (1.2, 2.8, 0.9), 2.4),
         ("kosze i derka od tylu", 172, 30, (0, 2.9, 1.0), 4.2),
         ("wieniec od przodu", 18, 8, (0, 3.8, -2.0), 2.8),
         ("wieniec z boku, wstazki w grzywie", 74, 14, (0.3, 4.1, -1.8), 2.8),
         ("strzemie, haft, peczek ziol", 66, 12, (0.9, 2.65, -1.1), 2.6),
         ("strzemie od przodu", 28, 14, (0.9, 2.95, -1.3), 2.2),
         ("siodlo i snop na tybince", 76, 18, (0.3, 3.6, -0.4), 2.9),
         ("wstazki w ogonie", 168, 14, (0, 2.3, 2.1), 2.2)]
CFG = dict(riders=("zelazny_lord", "straznik_lasu", "wladca_nocy"), hangs=("Kosze", "Ziola", "Sprzet"), close=CLOSE)

if __name__ == "__main__":
    import lux_board as B
    B.NOT_WORN = (*B.NOT_WORN, "Wieniec", "Kosze", "Ziola", "Kwiaty", "Wstazki", "Sprzet")
    if "--variant" in sys.argv:
        VARIANT = sys.argv[sys.argv.index("--variant") + 1]
    run(Meadow, styles, "gear_mountskin_meadow", "Barwy Łąk", "art/mounts/gear/gear_mountskin_meadow.glb", "v1", **CFG)
