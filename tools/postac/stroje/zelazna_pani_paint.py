"""Painter layers of the outfit "Zelazna Pani" (postac.zelazna_pani): blued, engraved plate, the house's tower, the skirt's
leather, the cape's border. The canvas (su, sv in studs from the middle and the bottom) is uczen_akademii_paint.Canvas.
"""

import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402,F401,I001
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import wladca_nocy as M  # noqa: E402
import zelazny_lord_paint as ZP  # noqa: E402
from uczen_akademii import K, P  # noqa: E402
from wladca_nocy_kit import mix, noise  # noqa: E402

IRON, IRON_D, IRON_L = "#565C66", "#2B2F36", "#A2A9B2"  # the Iron Lord's metal, better kept: a blued sheen
BRASS, BRASS_D, BRASS_L = "#A07C3E", "#4A3518", "#D0AD68"  # his old brass
SILVER = "#B4B9BF"
WINE, WINE_D, WINE_L = "#4B1420", "#2C0C15", "#8A3A47"
LEATHER, LEATHER_D = "#3C2A26", "#1E1514"


def rgb(h, k=1.0):
    return P.rgb8(np.clip(P.hexf(h) * k, 0, 1))


def rim_dist(cv, rims):
    d = np.minimum(cv.sv, cv.H - cv.sv) if rims == "all" else cv.sv.copy() if rims == "low" else np.full_like(cv.sv, 9.0)
    if not cv.closed:
        d = np.minimum(d, np.clip(cv.edge, 0, None))
    return d


def steel(cv, st):
    """Blued steel: a cool brushed ground, temper colours in patches, `layers` (engraving), a rolled brass or steel rim, wear."""
    seed, rims, w = st.get("seed", 1), st.get("rims", "all"), st.get("rim", 0.030)
    P.base(cv, st.get("col", IRON), weave=0.0, mottle=0.05)
    n1, n2 = noise(cv, 0.28, seed), noise(cv, 0.08, seed + 1)
    s = P.value_noise(cv.h, max(4, cv.w // 10), 2, cv.rng)
    s = np.asarray(Image.fromarray(((s + 1) * 127).astype(np.uint8)).resize((cv.w, cv.h), Image.BILINEAR), np.float32) / 127 - 1
    cv.mul((0.80 + 0.32 * np.clip(cv.V, 0, 1)) * (1 + 0.05 * s + 0.07 * n1))
    mix(cv, np.clip(n1 * 0.9 - 0.1, 0, 1) * 0.38, "#4A5670")
    mix(cv, np.clip(-n1 * 0.8 + n2 * 0.5 - 0.30, 0, 1) * 0.42, "#5C4636")
    cv.hgt = cv.hgt + 0.05 * n2
    for f in st.get("layers", []):
        f(cv)
    d = rim_dist(cv, rims)
    if w:
        t = np.clip(d / w, 0, 1)
        m = (d < w).astype(np.float32)
        cv.mul(1 - 0.42 * np.exp(-np.clip(d - w, 0, None) / 0.040) * (d >= w))
        c = P.hexf(st.get("rim_col", IRON_L))[None, None, :] * (0.60 + 0.52 * np.sin(np.pi * t))[..., None]
        cv.img = cv.img * (1 - m[..., None]) + c * m[..., None]
        ln = np.exp(-((d - w) / 0.008) ** 2)
        mix(cv, ln * 0.85, "#0E1013", False)
        cv.hgt = np.maximum(cv.hgt, m * 0.8 * np.sin(np.pi * t)) - 0.5 * ln
    r = random.Random(seed)
    bare = np.clip((noise(cv, 0.05, seed + 7) * 0.6 + n1 * 0.5 - 0.10) * 3, 0, 1) * np.exp(-d / 0.026) * st.get("rub", 0.7)
    mix(cv, bare, "#B9C0C8", False)
    lw = max(1, int(cv.ppu * 0.006))

    def scratch(q):
        for k in range(int(st.get("scratches", 14) * min(2.0, cv.W * cv.H))):
            x, y, a = r.random() * cv.w, r.random() * cv.h, r.gauss(-0.6, 0.5)
            ln_ = (r.uniform(0.14, 0.32) if k % 5 == 0 else r.uniform(0.04, 0.12)) * cv.ppu
            e = (x + math.cos(a) * ln_, y + math.sin(a) * ln_)
            q.line((x, y + lw, e[0], e[1] + lw), fill=(190, 198, 208, 100), width=lw)
            q.line((x, y, *e), fill=(20, 22, 26, 150), width=lw)
    cv.overlay(scratch, relief=-0.2)


_paint = P.paint_piece


def paint_piece(cv, st, fold=None, row_v=None):
    if st.get("kind") == "steel":
        cv.relief = 0.0
        return steel(cv, st)
    return _paint(cv, st, fold, row_v)


P.paint_piece = paint_piece


# ---------------------------------------------------------------------------------------------------------------
# lines on a piece: where an etched band runs


def low(off):
    return lambda cv: [(q, off) for q in np.linspace(-cv.half_at(off) + 0.02, cv.half_at(off) - 0.02, 60)]


def top(off):
    return lambda cv: [(q, cv.H - off) for q in np.linspace(-cv.half_at(cv.H - off) + 0.02, cv.half_at(cv.H - off) - 0.02, 60)]


def side(s, off, v0=0.06, v1=0.94):
    return lambda cv: [(s * (cv.half_at(q) - off), q) for q in np.linspace(cv.H * v0, cv.H * v1, 50)]


def middle(v0=0.05, v1=0.95):
    return lambda cv: [(0.0, q) for q in np.linspace(cv.H * v0, cv.H * v1, 40)]


def etched(path, w=0.052, vine=0.036, step=0.080, col=SILVER, line=BRASS, seed=1):
    """A band of acid-etched work: the ground bitten dark, a vine left standing in pale steel, a thin brass line on both sides."""
    vine_ = M.lay_vine(path, vine, step, col, "#0C0E11", seed, 0.18)

    def f(cv):
        pts = path(cv)
        _, s, d = M.cord_mask(cv, pts, w)
        m = np.clip((w - d) / 0.010, 0, 1)
        cv.img = cv.img * (1 - 0.72 * m[..., None]) + P.hexf("#15181D")[None, None, :] * 0.72 * m[..., None]
        cv.hgt = cv.hgt - 0.35 * m
        e = np.exp(-((d - w) / 0.0085) ** 2)
        cv.img = cv.img * (1 - e[..., None]) + P.hexf(line)[None, None, :] * 1.05 * e[..., None]
        cv.hgt = np.maximum(cv.hgt, e * 0.5)
        vine_(cv)
    return f


def rib(w=0.030, amount=0.34, col=None):
    """The raised keel down the middle of a petal: a lit crest and shaded flanks."""
    def f(cv):
        k = np.clip(cv.V / 0.08, 0, 1) * np.clip((1.0 - cv.V) / 0.03, 0, 1)
        c = np.exp(-(cv.su / (w * 0.5)) ** 2) * k
        if col:
            cv.img = cv.img * (1 - 0.8 * c[..., None]) + P.hexf(col)[None, None, :] * 0.8 * c[..., None]
        cv.mul(1 + amount * c - amount * 0.8 * np.exp(-((np.abs(cv.su) - w * 1.3) / (w * 0.6)) ** 2) * k)
        cv.hgt = np.maximum(cv.hgt, c * 0.9)
    return f


def veins(n=4, w=0.0085, amount=0.5):
    """Engraved lines that spring from the keel and bend up towards the rim, like the veins of a leaf."""
    def f(cv):
        def draw(d, o, c):
            for s in (-1, 1):
                for k in range(n):
                    v0 = 0.10 + 0.62 * k / n
                    pts = []
                    for q in np.linspace(0, 1, 9):
                        sv = cv.H * (v0 + 0.24 * q ** 1.5)
                        pts.append(cv.px(s * (0.030 + (cv.half_at(sv) - 0.075) * q), sv))
                    d.line([(x + o, y + o) for x, y in pts], fill=c, width=max(1, int(w * cv.ppu)), joint="curve")
        cv.overlay(lambda d: draw(d, max(1, int(0.007 * cv.ppu)), (196, 204, 214, int(150 * amount))), relief=0.0)
        cv.overlay(lambda d: draw(d, 0, (14, 16, 20, int(330 * amount))), relief=-0.5)
    return f


def rivets(path, step=0.13, r_=0.018, col=BRASS_L, seed=1):
    def f(cv):
        r = random.Random(seed)
        pts = path(cv)
        out, acc = [], step * 0.5
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            while acc < L:
                out.append((x0 + (x1 - x0) * acc / L, y0 + (y1 - y0) * acc / L))
                acc += step * r.uniform(0.88, 1.12)
            acc -= L

        def draw(d):
            for su, sv in out:
                x, y = cv.px(su, sv)
                q = max(1.5, r_ * r.uniform(0.9, 1.1) * cv.ppu)
                d.ellipse((x - q * 1.5, y - q * 1.3, x + q * 1.5, y + q * 1.8), fill=(10, 10, 12, 210))
                d.ellipse((x - q, y - q, x + q, y + q), fill=rgb(col, 0.78))
                d.ellipse((x - q * .6, y - q * .7, x + q * .2, y + q * .1), fill=rgb(col, 1.25))
        cv.overlay(draw, relief=0.8)
    return f


# ---------------------------------------------------------------------------------------------------------------
# the house: a tower under the Iron Lord's crown


def draw_tower(d, x, y, h, wall, dark, line, lw, crown=True, crown_col=None):
    """Centre x, y; h: the full height. A footed keep with three merlons on corbels, an arched gate, two slits, courses of
    stone; over it a small spiked crown (the Iron Lord's)."""
    H = h * (0.74 if crown else 1.0)
    b = y + h / 2
    w = H * 0.27

    def Q(a, c):
        return (x + a * H, b - c * H)
    body = [(-0.36, 0), (-0.36, 0.07), (-0.27, 0.15), (-0.235, 0.62), (-0.35, 0.71), (-0.35, 1.0), (-0.20, 1.0), (-0.20, 0.87), (-0.085, 0.87),
            (-0.085, 1.0), (0.085, 1.0), (0.085, 0.87), (0.20, 0.87), (0.20, 1.0), (0.35, 1.0), (0.35, 0.71), (0.235, 0.62), (0.27, 0.15), (0.36, 0.07), (0.36, 0)]
    pts = [Q(*q) for q in body]
    d.polygon(pts, fill=wall)
    if dark:
        thin = max(1, int(lw * 0.55))
        for k, c in enumerate((0.27, 0.39, 0.51)):
            d.line([Q(-0.24, c), Q(0.24, c)], fill=dark, width=thin)
            for a in ((-0.15, 0.03, 0.17), (-0.07, 0.10))[k % 2]:
                d.line([Q(a, c), Q(a, c + 0.11)], fill=dark, width=thin)
        d.line([Q(-0.35, 0.72), Q(0.35, 0.72)], fill=dark, width=max(1, int(lw * 0.9)))
        gate = [Q(-0.115, 0.0), Q(-0.115, 0.17)] + [Q(-0.115 * math.cos(a), 0.17 + 0.13 * math.sin(a)) for a in np.linspace(0, math.pi, 11)] + [Q(0.115, 0.0)]
        d.polygon(gate, fill=dark)
        for a in (-0.055, 0.0, 0.055):
            d.line([Q(a, 0.0), Q(a, 0.27)], fill=line, width=thin)
        for c in (0.08, 0.17):
            d.line([Q(-0.11, c), Q(0.11, c)], fill=line, width=thin)
        for a in (-0.12, 0.12):
            d.line([Q(a, 0.53), Q(a, 0.67)], fill=dark, width=max(2, int(w * 0.13)))
    if line:
        d.line(pts + [pts[0]], fill=line, width=lw, joint="curve")
    if crown:
        cy, ch, cw = b - H * 1.0 - h * 0.155, h * 0.20, H * 0.60
        n = 5
        tips = (0.72, 0.86, 1.0, 0.86, 0.72)
        q = [(x - cw / 2, cy + ch / 2), (x + cw / 2, cy + ch / 2)]
        for k in range(n - 1, -1, -1):
            cx = x - cw / 2 + cw * (k + 0.5) / n
            q += [(cx + cw / n * 0.5, cy + ch * 0.15), (cx, cy + ch / 2 - ch * tips[k])]
        q.append((x - cw / 2, cy + ch * 0.15))
        d.polygon(q, fill=crown_col or wall)
        if line:
            d.line(q + [q[0]], fill=line, width=max(1, int(lw * 0.8)), joint="curve")


def lay_tower(sv, h, wall=SILVER, dark="#1A0D11", line=BRASS, su=0.0, crown=True, thread=True, halo="#1C070D", lw=0.024, relief=0.85, crown_col=BRASS_L):
    """The arms at (su, sv); with `thread` laid stitches and a dark seat around it, so that it stands off the velvet."""
    def f(cv):
        x, y = cv.px(su, sv)
        hp = h * cv.ppu
        w = max(2, int(lw * h * cv.ppu))
        if halo:
            def back(d):
                for t in range(12):
                    o = w * 1.6
                    draw_tower(d, x + math.cos(t * math.pi / 6) * o, y + math.sin(t * math.pi / 6) * o, hp, rgb(halo), None, None, w, crown)
            cv.overlay(back, relief=0.0)
        before = cv.img.copy()
        cv.overlay(lambda d: draw_tower(d, x, y, hp, rgb(wall), rgb(dark), rgb(line), w, crown, rgb(crown_col)), relief=relief)
        m = (np.abs(cv.img - before).sum(axis=2) > 0.05).astype(np.float32)
        if thread:
            n = noise(cv, 0.09, 91)
            cv.mul(1 + m * (0.11 * np.sin((cv.su * 0.35 + cv.sv) * 2 * math.pi / 0.020) + 0.16 * n))
    return f


def lay_diaper(h=0.105, px=0.36, py=0.36, k=0.24, clear=None, seed=5):
    """The velvet's own figure: small towers and lozenges in standing pile, tone on tone (the dye takes it along)."""
    def f(cv):
        im = Image.new("L", (cv.w, cv.h), 0)
        d = ImageDraw.Draw(im)
        for j in range(int(cv.H / py) + 2):
            for i in range(-12, 13):
                su, sv = (i + 0.5 * (j % 2)) * px, (j + 0.4) * py
                if clear and abs(su - clear[0]) < clear[2] and abs(sv - clear[1]) < clear[3]:
                    continue
                x, y = cv.px(su, sv)
                draw_tower(d, x, y, h * cv.ppu, 255, None, None, 1, False)
                x, y = cv.px(su + px / 2, sv)
                q = h * 0.26 * cv.ppu
                d.polygon([(x, y - q * 1.5), (x + q, y), (x, y + q * 1.5), (x - q, y)], fill=200)
        m = np.asarray(im, np.float32) / 255 * (0.8 + 0.4 * noise(cv, 0.12, seed))
        cv.mul(1 + k * np.clip(m, 0, 1))
        cv.hgt = np.maximum(cv.hgt, 0.35 * m)
    return f


def lay_quilt(cell=0.135, amount=0.30):
    """Quilting in lozenges, a stitched line in every valley."""
    def f(cv):
        a, b = (cv.su * 1.25 + cv.sv) / cell / 1.6, (cv.su * 1.25 - cv.sv) / cell / 1.6
        m = np.minimum(np.abs(a - np.round(a)), np.abs(b - np.round(b)))
        ln = np.exp(-(m / 0.05) ** 2)
        cv.mul((1 - amount * 0.5 + amount * np.clip(m / 0.5, 0, 1) ** 0.6) * (1 - 0.42 * ln))
        cv.hgt = cv.hgt + np.clip(m / 0.5, 0, 1) ** 0.6 * 0.6 - 0.3 * ln
    return f


def lay_mail_grime(cv):
    cv.mul(1 + 0.18 * noise(cv, 0.25, 5))


def mail(col="#7A818A"):
    return dict(kind="mailz", col=col)


def _mail_paint(cv, st, fold=None, row_v=None):
    if st.get("kind") == "mailz":
        ZP.mail(cv, st["col"], st.get("ring", 0.036))
        for f in st.get("layers", []):
            f(cv)
        return
    paint_piece(cv, st, fold, row_v)


P.paint_piece = _mail_paint
_ = K
