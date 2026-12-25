"""Grzywa Slonca (postac.lew_slonce, mountskin_lion_sun): the lion that guards the temple. Ivory lamellar edged with
gold, a white cloth with a worn hem, dark leather. Signature: a broken half-disc of hammered gold blades that stands on a
crescent behind the mane, so it is seen over and beside the rider from the player's camera.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I lew_slonce.py --variant v3 --out DIR [--only sheet,close,...] [--fast]

v1 = broad flat blades; v2 = one gold, thick blades with a ridge that fan out fore and aft too;
v3 = every blade whole, crowns that grow out of the greaves, hammered narrower stirrups, brown patina. Saddle, girth and stirrups come from lew_baza.py."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import lew_baza as B  # noqa: E402
from lew_baza import CX, P, ZL, K, leather  # noqa: E402
from lew_pustynny import DesertLion  # noqa: E402  (its greaves and the smoothing of beaten plates)

GOLD, GOLD_D, GOLD_E, GROOVE = "#CE9F3A", "#6E4316", "#FBE3A6", "#24180A"  # one gold for the whole set (#D4AF37 of Data/Cosmetics, a hair
#                                     warmer: the evening light turns it lemon), its shade goes to brown, never to olive
IVORY, IVORY_D, IVORY_E = "#DDD1B4", "#A48C64", "#F7F0DD"
GOLD_IN = "#805A24"  # the inside and the tread of the stirrups: two tones under GOLD
CLOTH, THREAD, AMBER = "#E4DDCB", "#C29D34", "#FFD86A"

for _s, _p in (("sungold", (0.46, 0.64, 0.0, 0.0)), ("ivory", (0.50, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p


# ---------------------------------------------------------------------------------------------------------- painters
def hammered(x, y, w, h, seed, step=0.145):
    """Hammer dents: hollows that read 0.10-0.15 studs across, unevenly placed and unevenly deep, with calm metal between them.
    x, y = studs from the lower left corner. Returns (relief, light): the hollow, and its lit lower / shaded upper side."""
    r = np.random.default_rng(seed + 900)
    rel, lit = np.zeros(x.shape, np.float32), np.zeros(x.shape, np.float32)
    n = min(260, int(w * h / step ** 2) + 1)
    for a, b in zip(r.uniform(-0.02, w + 0.02, n), r.uniform(-0.02, h + 0.02, n)):
        q, k, t = r.uniform(0.065, 0.100), r.uniform(0.25, 1.0), r.uniform(0, math.pi)
        dx, dy = x - a, y - b
        u, v = (dx * math.cos(t) + dy * math.sin(t)) / q, (-dx * math.sin(t) + dy * math.cos(t)) / (q * r.uniform(0.72, 1.0))
        d = np.hypot(u, v)
        g = np.clip(1 - d * d, 0, 1) ** 1.5 * k
        rel = np.minimum(rel, -g)
        lit += np.clip(1 - d, 0, 1) * d * 2.2 * k * np.clip(-dy / q, -1, 1)
    return rel, np.clip(lit, -1, 1)


def lay_gilt(col=GOLD, seed=1, dark=0.12, dents=1.0):
    """The set's one gold: an even sheet with soft hammer dents, a breath of tarnish. No grain, no smears."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.30), np.random.default_rng(seed + 700))
        rel, lit = hammered(cv.su + cv.W / 2, cv.sv, cv.W, cv.H, seed)
        cv.img = (np.broadcast_to(P.hexf(col), cv.img.shape) * (1 + 0.04 * n + 0.10 * dents * lit)[..., None]).astype(np.float32)
        cv.img = L.mix(cv.img, GOLD_D, dark * smooth(0.3, 0.9, n))
        cv.img = L.mix(cv.img, GOLD_D, min(0.5, 0.32 * dents) * smooth(0.30, 1.0, -rel))  # brown patina stays in the dents
        cv.hgt = 0.26 * dents * rel
    return f


def lay_line(where, w=0.010, lip=0.014, depth=1.0):
    """A clean groove with one lit lip. where(cv) = signed distance in studs, + on the lit side."""
    def f(cv):
        d = where(cv)
        g, e = np.exp(-(d / w) ** 2), np.exp(-((d - w - lip) / lip) ** 2)
        cv.img = L.mix(cv.img, GROOVE, g * 0.82 * depth)
        cv.img = L.mix(cv.img, GOLD_E, e * 0.45 * depth)
        cv.hgt = cv.hgt - 1.2 * g * depth + 0.4 * e
    return f


def rim_d(cv, sides=True):
    d = np.minimum(cv.sv, cv.H - cv.sv)
    return np.minimum(d, cv.edge) if sides and not cv.closed else d


def lay_gold_rim(w=0.070, bottom=None, top=None, sides=True, start=0.0):
    """The gold binding of an ivory plate: a band of its own metal, round in section, a black crease where it meets the
    ivory. `bottom`/`top` = other widths there (0 = none)."""
    def f(cv):
        b, t = w if bottom is None else bottom, w if top is None else top
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.06), np.random.default_rng(17))
        x = np.full(cv.img.shape[:2], 9.0)  # 0 at the outer edge .. 1 at the crease
        for d, ww in ((cv.sv, b), (cv.H - cv.sv, t), (cv.edge if sides and not cv.closed else None, w)):
            if d is not None and ww > 0:
                x = np.minimum(x, (d - start) / ww)
        k = smooth(1.03, 0.97, x)
        round_ = np.sqrt(np.clip(1 - ((np.clip(x, 0, 1) - 0.45) / 0.62) ** 2, 0, 1))
        c = L.mix(np.broadcast_to(P.hexf(GOLD), cv.img.shape) * (0.94 + 0.12 * round_ + 0.05 * n)[..., None], GOLD_D, 0.72 * (1 - round_))
        cv.img = cv.img * (1 - k[..., None]) + c.astype(np.float32) * k[..., None]
        cv.img = L.mix(cv.img, GOLD_E, k * np.exp(-((x - 0.42) / 0.17) ** 2) * np.clip(0.62 + 0.45 * n, 0.15, 0.95))
        cv.img = L.mix(cv.img, GROOVE, np.exp(-((x - 1.08) / 0.12) ** 2) * 0.85)
        cv.mul(1 - 0.30 * np.exp(-((x - 1.35) / 0.35) ** 2))
        cv.hgt = np.where(k > 0.5, 1.3 * round_, cv.hgt) - 1.0 * np.exp(-((x - 1.08) / 0.12) ** 2)
    return f


def lay_aged(seed=1, cracks=7):
    """Old ivory: warm in the hollows, a grain of fine lines, a few hair cracks filled with brown."""
    def f(cv):
        r = np.random.default_rng(seed + 60)
        n = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.22), r)
        q = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.03), r)
        cv.img = L.mix(cv.img, IVORY_D, np.clip(0.34 * smooth(0.05, 0.8, n + 0.3 * q), 0, 1))
        cv.img = L.mix(cv.img, IVORY_E, np.clip(0.30 * smooth(0.0, -0.8, n), 0, 1))
        cv.mul(1 + 0.025 * np.sin(cv.su / 0.017 + 3 * n) + 0.03 * q)
        for _ in range(cracks):
            x, y = r.uniform(-0.45, 0.45) * cv.W, r.uniform(0.1, 0.9) * cv.H
            a, ln = r.uniform(1.2, 1.9), r.uniform(0.08, 0.22)
            u, v = (cv.su - x) * math.cos(a) + (cv.sv - y) * math.sin(a), -(cv.su - x) * math.sin(a) + (cv.sv - y) * math.cos(a)
            c = np.exp(-((v - 0.014 * np.sin(u * 38 + x * 9)) / 0.0055) ** 2) * smooth(ln, ln * 0.6, np.abs(u))
            cv.img = L.mix(cv.img, "#5E4326", c * 0.60)
            cv.hgt = cv.hgt - 0.5 * c
    return f


def ivory(seed, layers=(), rim=True, cracks=7, dens=1.0, **kw):
    lay = [lay_aged(seed, cracks)] + list(layers)
    if rim:
        lay.append(lay_gold_rim(**kw))
    return dict(kind="cloth", col=IVORY, weave=0.0, mottle=0.03, fold_amount=0.0, edge_light=0.0, density=dens, layers=lay)


def gilt(seed, layers=(), col=GOLD, rim=0.0, dens=1.0, dents=1.0):
    lay = [lay_gilt(col, seed, dents=dents)] + list(layers)
    if rim:
        lay += [lay_line(lambda cv: rim - rim_d(cv), 0.009, 0.012), lay_lip()]
    return dict(kind="cloth", col=col, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=dens, layers=lay)


def lay_lip(w=0.020):
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.06), np.random.default_rng(3))
        cv.img = L.mix(cv.img, GOLD_E, smooth(w, w * 0.4, rim_d(cv)) * np.clip(0.7 + 0.5 * n, 0.2, 0.95))
    return f


def lay_lamellar(w=0.17, y0=0.16, y1=0.84, seed=1):
    """Ivory plates laced side by side: each slightly round with a crisp dark gap, a rounded foot, two gold studs."""
    def f(cv):
        r = np.random.default_rng(seed)
        n = max(3, int(round(cv.W / w)))
        x = cv.U * n
        c = np.clip(np.floor(x).astype(int), 0, n - 1)
        a = (x - c - 0.5) * 2
        ww, v = cv.W / n, cv.sv / cv.H
        on = smooth(y0 - 0.015, y0, v) * smooth(y1 + 0.015, y1, v)
        tone = r.uniform(0.90, 1.06, n)[c]
        cv.mul(1 + on * (tone * (1.05 - 0.20 * a ** 2 - 0.10 * a) - 1))
        gap = np.exp(-((1 - np.abs(a)) * ww / 2 / 0.0075) ** 2) * on
        foot = (v - y0) * cv.H - 0.045 * a ** 2  # the rounded feet
        low = smooth(0.006, -0.006, foot) * on
        lip = np.exp(-((foot - 0.016) / 0.009) ** 2) * on
        cv.img = L.mix(cv.img, "#2A1A0E", np.clip(gap * 0.88 + low * 0.85, 0, 0.9))
        cv.img = L.mix(cv.img, IVORY_E, np.exp(-((a + 0.72) * ww / 2 / 0.010) ** 2) * on * 0.5 * (1 - low))
        cv.img = L.mix(cv.img, GOLD, lip * 0.80)
        cv.hgt = cv.hgt + on * (0.8 * (1 - a ** 2) - 1.2 * gap - 1.0 * low)
        for q in (y1 - 0.13, y0 + 0.24):
            d = np.hypot(a * ww / 2, (v - q) * cv.H)
            m = smooth(0.021, 0.016, d) * on
            cv.mul(1 - 0.45 * np.exp(-((d - 0.024) / 0.007) ** 2) * on)
            cv.img = L.mix(cv.img, GOLD_E, m * 0.95)
            cv.hgt = cv.hgt + 1.2 * m
    return f


def sun_shapes(cx, cy, R, rays=12, half=False):
    """The temple's own sun: a plain disc, a thin ring apart from it, then straight and flaming rays in turn, all cut free of
    each other. Returns (polygons) in studs."""
    out = []
    t = np.linspace(0, 2 * math.pi, 28)
    out.append([(cx + math.cos(a) * R * 0.30, cy + math.sin(a) * R * 0.30) for a in t])
    ring = [(cx + math.cos(a) * R * 0.44, cy + math.sin(a) * R * 0.44) for a in t] + [(cx + math.cos(a) * R * 0.375, cy + math.sin(a) * R * 0.375) for a in t[::-1]]
    out.append(ring)
    for k in range(rays):
        a = 2 * math.pi * k / rays + math.pi / 2
        flame = k % 2
        ln = R * (0.84 if flame else 1.0)
        l_, r_ = [], []
        for s in np.linspace(0, 1, 9):
            q = R * 0.50 + (ln - R * 0.50) * s
            w = R * 0.105 * (1 - s) ** (0.7 if flame else 1.0) + 0.002
            o = R * 0.055 * math.sin(s * 2 * math.pi) * (1 - 0.3 * s) if flame else 0
            for side, L_ in ((1, l_), (-1, r_)):
                L_.append((cx + math.cos(a) * q - math.sin(a) * (o + side * w), cy + math.sin(a) * q + math.cos(a) * (o + side * w)))
        out.append(l_ + r_[::-1])
    return out


def lay_emblem(cx, cy, R, col=GOLD, line=GROOVE, lit=GOLD_E, cut=0.9, raised=1.0, rays=12, sy=1.0):
    """The sun let into (or sewn on) a field: cx -1..1, cy 0..1, R in studs; a crisp dark outline round every ray."""
    from PIL import Image, ImageDraw

    def f(cv):
        q = 5
        im = Image.new("L", (cv.w * q, cv.h * q), 0)
        d = ImageDraw.Draw(im)
        for poly in sun_shapes(cx * cv.W / 2, 0, R, rays):
            d.polygon([(a * q, b * q) for a, b in (cv.px(x, cy * cv.H + y * sy) for x, y in poly)], fill=255)
        m = np.asarray(im.resize((cv.w, cv.h), Image.BOX), np.float32) / 255
        px = max(1.0, cv.ppu * 0.011)
        near = np.clip(K.blur(m, px * 1.3) * 2.6, 0, 1) * (1 - m)
        soft = K.blur(m, px)
        cv.img = L.mix(cv.img, line, near * cut)
        lum = np.clip(0.80 + 0.35 * soft, 0, 1.2)
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), np.random.default_rng(8))
        c = P.hexf(col)[None, None] * (lum + 0.10 * n)[..., None]
        cv.img = (cv.img * (1 - m[..., None]) + c * m[..., None]).astype(np.float32)
        s = max(1, int(round(px * 1.5)))
        up = np.clip(soft - np.roll(soft, -s, 0), -1, 1)
        cv.img = L.mix(cv.img, lit, np.clip(-up, 0, 1) * m * 0.9)
        cv.mul(1 - 0.45 * np.clip(up, 0, 1) * m)
        cv.hgt = cv.hgt + raised * soft - 0.9 * near
    return f


def lay_ray(seed=1, w=0.52, cols=(-1, -1, -0.24, 0, 0.24, 1, 1)):
    """A blade beaten out of sheet: hammer dents, a raised ridge, a bright edge worn unevenly, brown patina at the root, in
    the dents and along both feet of the ridge; bright yellow only on the edges. `cols` = where the columns of the mesh stand across the blade (-1..1): the outer two are its
    thickness."""
    def f(cv):
        r = np.random.default_rng(seed)
        q = cv.U * (len(cols) - 1)
        v = cv.V
        half = np.interp(v, (0, 0.20, 0.48, 0.76, 1.0), (0.80, 1.0, 0.74, 0.40, 0.02)) * w / 2  # the blade's true half width there
        x = np.interp(q, np.arange(len(cols)), cols) * half
        rel, lit = hammered(x + w / 2, cv.sv, w, cv.H, seed)
        n = P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.30), r)
        e = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.055), r)
        tone = np.interp(v, (0, 0.14, 0.32, 0.50, 0.72, 1.0), (0.90, 0.72, 0.36, 0.14, 0.03, 0.0)) * (1 + 0.25 * n)  # how much of the brown patina
        cv.img = (P.hexf(GOLD)[None, None] * (1 + 0.03 * n + 0.11 * lit * smooth(0.02, 0.07, half))[..., None]).astype(np.float32)
        cv.img = L.mix(cv.img, GOLD_D, np.clip(tone + 0.20 * smooth(0.35, 1.0, -rel) * smooth(0.03, 0.08, half), 0, 0.92))
        thick = len(cols) > 5
        cv.img = L.mix(cv.img, "#FFEBB4", 0.12 * smooth(0.40, 0.72, v))
        side = (np.minimum(q, len(cols) - 1 - q) < 1) if thick else np.zeros(x.shape, bool)
        d = half - np.abs(x)
        lip = np.maximum(smooth(0.026, 0.008, d) * ~side, 0.55 * side) * (1.0 if thick else 0.6)
        cv.img = L.mix(cv.img, GOLD_E, lip * np.clip(0.62 + 0.55 * e, 0.12, 0.95) * smooth(0.04, 0.25, v))
        if thick:  # a soft shade along both feet of the ridge, its crest rubbed
            foot = np.exp(-((np.abs(x) - 0.24 * half) / np.minimum(0.014, 0.1 + half)) ** 2) * smooth(0.02, 0.06, half)
            cv.img = L.mix(cv.img, GOLD_D, 0.62 * foot)
        cv.img = L.mix(cv.img, GOLD_E, np.exp(-(x / 0.012) ** 2) * np.clip(0.50 + 0.40 * e, 0.1, 0.8) * smooth(0.10, 0.30, v))
        cv.hgt = 0.34 * rel * smooth(0.03, 0.08, half) * ~side
    return f


def lay_embroidered(w=0.15, inset=0.035):
    """The cloth's border: two couched gold lines, between them small half suns that never get cut."""
    def f(cv):
        d = np.minimum(cv.sv, cv.edge) - inset
        along = np.where(cv.sv < cv.edge, cv.su, cv.sv)
        lum = cv.img.mean(2, keepdims=True) / max(1e-4, float(cv.img.mean()))
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.04), np.random.default_rng(12))

        def put(k, c=THREAD):
            k = np.clip(k * np.clip(0.95 + 0.30 * n, 0.3, 1), 0, 1)[..., None]
            cv.img = (cv.img * (1 - k) + P.hexf(c) * lum * k).astype(np.float32)
            cv.hgt = cv.hgt + 0.7 * k[..., 0]
        put(smooth(0.016, 0.010, np.abs(d - 0.018)))
        put(smooth(0.011, 0.006, np.abs(d - w)))
        p = 0.17
        x, y = (np.modf(along / p + 100)[0] - 0.5) * p, d - 0.040
        h, a = np.hypot(x, y), np.arctan2(x, y)
        g = np.abs(np.modf(a / 0.62 + 10.5)[0] - 0.5) * 2
        put((y > 0) * smooth(0.034, 0.028, h))
        put((y > 0) * (h > 0.042) * smooth(0.085, 0.078, h) * smooth(0.55, 0.40, g))
        for q in (-0.004, 0.040):
            cv.mul(1 - 0.30 * np.exp(-((d - q) / 0.008) ** 2))
    return f


def lay_worn_hem(up=0.42, seed=5):
    """Road dirt climbing from the hem in tongues, threads worn grey, a few pulled threads."""
    def f(cv):
        r = np.random.default_rng(seed)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.10), r)
        q = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.03), r)
        cv.img = L.mix(cv.img, "#6E5B42", np.clip(0.78 * smooth(up, 0.0, cv.sv + 0.13 * n) + 0.12 * q, 0, 0.75))
        cv.img = L.mix(cv.img, "#3B2C1D", smooth(0.05, 0.0, cv.sv + 0.03 * q) * 0.6)
        th = np.abs(np.modf(cv.su / 0.021 + 60 + 0.25 * n)[0] - 0.5) * 2
        cv.mul(1 - 0.35 * smooth(0.13, 0.0, cv.sv) * (th > 0.7))
    return f


def sun_fig(d, at):
    for poly in sun_shapes(0.5, 0.5, 0.50, 12):
        d.polygon([at(x, y) for x, y in poly], fill=255)


def sun_cut(d, at):
    a, b = at(0.5, 0.5)
    for r in (0.09,):
        q = r * at.s
        d.ellipse((a - q, b - q, a + q, b + q), outline=255, width=int(0.018 * at.s))


def styles():
    st = B.base_styles()
    none = dict(kind="cloth", weave=0.0, fold_amount=0.0, edge_light=0.0)
    for k in range(3):
        st["rump%d" % k] = ivory(30 + k, [lay_lamellar(0.165, 0.20, 0.93, seed=k)], top=0.0, w=0.048, bottom=0.066, start=0.062)
    for k in range(4):
        st["pauld%d" % k] = ivory(40 + k, [lay_halfsun()] if k == 0 else [lay_lamellar(0.165, 0.27, 0.93, seed=5 + k)],
                                  w=0.046, bottom=0.075, top=0.0 if k else 0.05, start=0.069, cracks=9 if k == 0 else 3)
    st["breast"] = ivory(50, [lay_line(lambda cv: rim_d(cv) - 0.185, 0.008, 0.012)], w=0.062, start=0.072, cracks=10, dens=1.35)
    st["boss"] = gilt(51, [lay_emblem(0, 0.5, 0.20, col="#D2A544", rays=10)], rim=0.040)
    st["sundisc"] = ivory(55, [lay_emblem(0, 0.5, 0.255)], w=0.045, start=0.045, cracks=3, dens=1.4)
    st["face"] = ivory(52, [lay_line(lambda cv: np.abs(cv.su) - 0.045, 0.008, 0.010, 0.7)], w=0.040, start=0.055, dens=1.4, cracks=4)
    st["greave"] = ivory(53, [lay_hoops()], w=0.05, bottom=0.060, top=0.050, start=0.125, sides=False)
    st["cres"] = ivory(54, [lay_beads()], w=0.055, cracks=9)
    for k in (0, 2):
        st["ray%d" % k] = dict(none, col=GOLD, mottle=0.0, layers=[lay_ray(k + 3)])
    st["raysmall"] = dict(none, col=GOLD, mottle=0.0, layers=[lay_ray(9, 0.105, (-1, 0, 1))])
    st["crown"] = gilt(56, [lay_rising()], rim=0.0, dents=0.6)
    st["gem"] = dict(none, col="#E9A83A", mottle=0.15, layers=[L.lay_grad([(0, "#7A4310"), (0.55, "#E9A83A"), (1, "#FFF0B8")])])
    st["cloth"] = dict(kind="cloth", col=CLOTH, weave=0.06, weave_period=0.030, mottle=0.07, slub=0.04, fold_amount=0.42, edge_light=0.05, layers=[
        ZL.lay_wool_folds(0.30, 0.06), lay_embroidered(), lay_worn_hem()])
    st["tatter"] = dict(kind="cloth", col="#8F7C5E", weave=0.10, mottle=0.12, fold_amount=0.0, edge_light=0.0, layers=[
        L.lay_grad([(0, "#4A3826"), (0.7, "#8F7C5E"), (1, "#7A6547")])])
    st["lappet"] = dict(kind="cloth", col=CLOTH, weave=0.06, mottle=0.08, fold_amount=0.5, edge_light=0.0, layers=[
        lay_pleats(), lay_worn_hem(0.16, 9)])
    st["rug"] = dict(kind="cloth", col=CLOTH, weave=0.06, mottle=0.08, fold_amount=0.0, layers=[lay_worn_hem(0.10, 7), lay_edge_thread()])
    # the base's pieces in this set's colours
    st["cantle"] = ivory(18, [lay_emblem(0, 0.60, 0.27)], w=0.055, bottom=0.05, top=0.05, cracks=8)
    st["pommel"] = ivory(19, [lay_emblem(0, 0.60, 0.10, rays=8)], w=0.045, bottom=0.04, top=0.04)
    st["stirrup"] = gilt(20, rim=0.036, dents=1.6)
    st["tread"] = gilt(21, col=GOLD_IN, dents=0.7)
    st["nail"] = gilt(22)
    for sd in (-1, 1):
        st["flap%d" % sd] = leather("#4A2C1C", 3, layers=[
            L.lay_stitches((0.15,), seed=4, col="#C9A566"), B.lay_tooled(-sd, sun_fig, sun_cut, box=(-0.36, 0.06, 0.20, 0.86), raised="#A97A3C"),
            B.lay_light_rim(col="#A67C50")], stitch=False, rub=0.25)
    st["seat"] = leather("#3F2618", 1, layers=[B.lay_pads()], rub=0.35, rub_col="#8A6644")
    st["padded"] = leather("#3F2618", 2, layers=[B.lay_quilt()], rub_col="#8A6644")
    return st


def lay_halfsun(n=9):
    """The top lame: rays engraved up from the middle of its lower edge, cut lines only, ivory between."""
    def f(cv):
        x, y = cv.su, cv.sv - 0.13
        d, a = np.hypot(x, y), np.arctan2(x, np.maximum(y, 1e-3))
        g = (a / math.pi * n + 50) % 1.0 - 0.5
        odd = np.round(a / math.pi * n).astype(int) % 2 == 0
        long = np.where(odd, 0.62, 0.46)
        t = np.clip((d - 0.20) / (long - 0.20), 0, 1)
        half = 0.36 * (1 - t)
        s = (half - np.abs((g + 0.5) % 1.0 - 0.5)) * math.pi / n * np.maximum(d, 0.05)
        on = (d > 0.20) * (y > 0.0)
        body = on * smooth(0.0, 0.006, s) * (d < long)
        cv.img = L.mix(cv.img, GROOVE, on * np.exp(-(s / 0.008) ** 2) * (d < long) * 0.75)
        cv.img = L.mix(cv.img, GOLD, body * 0.92)
        cv.img = L.mix(cv.img, GOLD_E, body * np.exp(-((g + 0.5) % 1.0 - 0.5) ** 2 / 0.05 ** 2) * 0.6)
        disc = (y > 0) * smooth(0.155, 0.149, d)
        cv.img = L.mix(cv.img, GROOVE, (y > 0) * np.exp(-((d - 0.160) / 0.009) ** 2) * 0.85)
        cv.img = L.mix(cv.img, GOLD, disc * 0.95)
        cv.img = L.mix(cv.img, GOLD_E, disc * np.exp(-((d - 0.125) / 0.014) ** 2) * 0.8)
        cv.hgt = cv.hgt + 1.0 * body + 1.2 * disc
    return f


def lay_rising():
    """The front greaves' knee: a half sun raised at the foot of the plate, a cut line from it into every point, a worn edge."""
    def f(cv):
        x, y = cv.su, cv.sv - 0.06
        d, a = np.hypot(x, y), np.arctan2(x, np.maximum(y, 1e-3))
        g = np.abs(np.modf(a / 0.42 + 10.5)[0] - 0.5) * 0.42 * np.maximum(d, 0.05)
        k = np.exp(-(g / 0.008) ** 2) * (d > 0.105) * (y > 0) * smooth(0.02, 0.05, rim_d(cv))
        cv.img = L.mix(cv.img, GOLD_D, 0.45 * k)
        ring = np.exp(-((d - 0.092) / 0.009) ** 2) * (y > -0.02)
        cv.img = L.mix(cv.img, GROOVE, 0.65 * ring)
        cv.img = L.mix(cv.img, GOLD_E, 0.6 * smooth(0.075, 0.03, np.hypot(x + 0.02, y - 0.045)))
        cv.img = L.mix(cv.img, GOLD_E, 0.55 * smooth(0.030, 0.016, np.minimum(cv.H - cv.sv, cv.edge)))
        cv.img = L.mix(cv.img, GROOVE, 0.92 * smooth(0.062, 0.044, cv.sv))  # the dark line where it leaves the greave's rim
        cv.hgt = cv.hgt - 0.4 * k - ring + 1.0 * smooth(0.088, 0.070, d) * (y > -0.02)
    return f


def lay_hoops(at=(0.42, 0.62)):
    def f(cv):
        for v in at:
            d = cv.sv - v * cv.H
            cv.img = L.mix(cv.img, GROOVE, np.exp(-(d / 0.009) ** 2) * 0.85)
            cv.img = L.mix(cv.img, GOLD, smooth(0.034, 0.030, np.abs(d - 0.044)))
            cv.img = L.mix(cv.img, GOLD_D, 0.8 * np.exp(-((np.abs(d - 0.044) - 0.030) / 0.010) ** 2))
            cv.img = L.mix(cv.img, GOLD_E, np.exp(-((d - 0.048) / 0.008) ** 2) * 0.65)
            cv.img = L.mix(cv.img, GROOVE, np.exp(-((d - 0.084) / 0.007) ** 2) * 0.7)
            cv.hgt = cv.hgt + 1.0 * smooth(0.036, 0.026, np.abs(d - 0.044)) - np.exp(-(d / 0.009) ** 2)
    return f


def lay_beads(step=0.16):
    """The crescent: a row of gold studs between two cut lines."""
    def f(cv):
        x = (np.modf(cv.su / step + 100.5)[0] - 0.5) * step
        d = np.hypot(x, cv.sv - cv.H / 2)
        cv.img = L.mix(cv.img, GROOVE, np.exp(-((d - 0.043) / 0.008) ** 2) * 0.8)
        m = smooth(0.038, 0.033, d)
        cv.img = L.mix(cv.img, GOLD, m)
        cv.img = L.mix(cv.img, GOLD_E, m * np.exp(-(np.hypot(x + 0.008, cv.sv - cv.H / 2 - 0.010) / 0.016) ** 2) * 0.95)
        cv.hgt = cv.hgt + 1.5 * m * np.sqrt(np.clip(1 - (d / 0.04) ** 2, 0, 1))
    return f


def lay_pleats(p=0.115):
    def f(cv):
        t = np.modf(cv.su / p + 50)[0]
        cv.mul(1.06 - 0.46 * np.exp(-(t / 0.16) ** 2) - 0.12 * t)
        cv.hgt = cv.hgt + 0.9 * np.sin(np.pi * t)
        k = smooth(0.030, 0.026, np.abs(cv.sv - 0.060))
        cv.img = L.mix(cv.img, THREAD, k * 0.85)
    return f


def lay_edge_thread():
    def f(cv):
        k = smooth(0.016, 0.011, np.abs(cv.sv - 0.055))
        cv.img = L.mix(cv.img, THREAD, k * 0.9)
        cv.hgt = cv.hgt + k
    return f


class SunLion(DesertLion):
    GIRTH_BUCKLE = (2.33, 0.165, 0.004)

    def __init__(self, variant):
        super().__init__(variant)
        # one corner on the inner side of the lion's strap: it turns past the buckle's rear edge at the elbow, 0.13 deeper than the
        # buckle, and still counted as 0.30 of coat over it; `settle` tore the buckle off the band for it
        self.coat &= ~(self.strap & (np.linalg.norm(self.st.m.pos - V(-0.775, 2.472, -0.273), axis=1) < 0.03))

    CHEST_RISE = 0.04
    APRON_SPAN = 75

    @staticmethod
    def flap_low(z):
        """The flap's front corner is cut round: with a square one the elbow lifts a point of leather beside the stirrup."""
        q = (np.asarray(z, float) - 0.34) / 0.66
        return 101 - 13 * np.abs(q) ** 3 - 15 * smooth(-0.45, -0.95, q)

    def leather_path(self, sd, o, fw):
        """As in the base, but its end is well back under the fender's lobe (it used to look out in front of it)."""
        low = self.br(-0.705, 40 * sd, 0.078)[0]
        up = self.br(-0.655, 32 * sd, -0.060)[0]
        c0, c1 = o + V(0, 0.055, 0) + fw * 0.015, (o + low) / 2 + V(sd * 0.045, 0.02, -0.055)
        h = np.linspace(0, 1, 5)[:, None]
        return np.concatenate([(1 - h) ** 2 * c0 + 2 * h * (1 - h) * c1 + h ** 2 * low, [up]])

    def bell(self, *a, **kw):
        pass

    # ------------------------------------------------------------------------------------------------ the sunburst
    HUB = V(CX, 3.42, -0.93)  # the middle of the fan
    LEAN = math.radians(13)  # its top leans forward, square to the player's camera and away from the rider's hands

    def fan(self, deg, r, off=0.0):
        """A point of the fan's plane: deg from +X up over the back, r from the hub; `off` toward the tail."""
        a = math.radians(deg)
        up, back = V(0, math.cos(self.LEAN), -math.sin(self.LEAN)), V(0, math.sin(self.LEAN), math.cos(self.LEAN))
        d = V(1, 0, 0) * math.cos(a) + up * math.sin(a)
        return self.HUB + d * r + back * off, d, back

    EDGE = 0.070  # how thick the sunburst's blades are at their edges

    def blade(self, name, p, d, back, ln, w, style, bind, part="Promienie", wave=0.0, bend=0.0, keel=0.045, share=None):
        """One blade, seen from both sides: a real edge `EDGE` thick, a bevel and a ridge that stands up from it. bend: its tip
        toward the tail, in studs."""
        s = np.array([0.0, 0.20, 0.48, 0.76, 1.0])
        wd = np.array([0.80, 1.0, 0.74, 0.40, 0.0])
        side = unit(np.cross(d, back))
        c = np.array([p + d * ln * q + side * wave * math.sin(q * 2 * math.pi) * (1 - 0.35 * q) + back * bend * q * q for q in s])
        half = w / 2 * wd
        th = self.EDGE / 2 * np.array([1, 1, 1, 0.92, 0.30])
        kl = keel * np.array([0.8, 1.0, 0.95, 0.70, 0.0])
        for f in (1, -1):
            rows = []
            for i in range(len(c)):
                hs = (0, th[i], th[i] + 0.38 * kl[i], th[i] + kl[i], th[i] + 0.38 * kl[i], th[i], 0)
                rows.append([c[i] + side * half[i] * x + back * f * h for x, h in zip((-1, -1, -0.24, 0, 0.24, 1, 1), hs)])
            self.st.grid(f"{name}{'f' if f > 0 else 'b'}", np.array(rows), "sungold", style, bind, part, uv="norm", share=share, inside=c.mean(0) - back * f * 6, dens=1.35)
            self.st.pieces[-1].flat = True  # beaten facets, a hard ridge

    def spike(self, name, p, d, back, ln, w, bind, part, keel=0.022):
        """A small blade of a boss: two bevelled faces that meet in sharp edges."""
        s, wd = np.array([0.0, 0.20, 0.48, 0.76, 1.0]), np.array([0.80, 1.0, 0.74, 0.40, 0.0])
        side, c = unit(np.cross(d, back)), p + d * (ln * s)[:, None]
        e = side[None] * (w / 2 * wd)[:, None]
        h = keel * np.array([0.7, 1.0, 0.9, 0.6, 0.0])[:, None]
        for f in (1, -1):
            self.st.grid(f"{name}{'f' if f > 0 else 'b'}", np.stack([c - e, c + back * h * f, c + e], 1), "sungold", "raysmall", bind, part, uv="norm", share="raysmall",
                         inside=c.mean(0) - back * f * 6, dens=1.6)
            self.st.pieces[-1].flat = True

    # angle, length from the hub, width, style
    BROAD = [(13, 2.62, .42, 0), (25, 3.12, .52, 2), (37, 2.52, .46, 0), (49, 3.18, .55, 2), (61, 2.42, .46, 0), (74, 2.80, .50, 2), (87, 2.36, .46, 0),
             (99, 2.74, .50, 2), (111, 2.38, .46, 0), (122, 3.02, .54, 2), (133, 2.46, .46, 0), (144, 3.16, .55, 2), (156, 2.52, .46, 0), (168, 2.80, .44, 2)]

    BAND = 1.16  # the crescent: its middle line, from the hub
    TILT = (8.0, 12.0)  # degrees that neighbours lean apart, one to the head, the next to the tail: a fan from the side as well

    def sunburst(self):
        """Blades of different length on an ivory crescent that lies over the rear of the mane."""
        b = self.rigid(V(CX, 4.35, -1.05), self.neck_skin, 60)
        r = np.random.default_rng(4)
        for i, (deg, R, w, k) in enumerate(self.BROAD):
            deg = deg + r.uniform(-1.6, 1.6)
            lean = 1 if i % 2 else -1
            near = i == 9  # beside the rider's left hand: upright, or the glove grazes it in the gallop
            p, d, back = self.fan(deg, 0.98, 0.0 if near else 0.05 * lean)
            a = math.radians(lean * r.uniform(*self.TILT) * (0.4 if near else 1.0))
            d, back = d * math.cos(a) + back * math.sin(a), back * math.cos(a) - d * math.sin(a)
            self.blade(f"ray{i}", p, d, back, R - 0.98, w, f"ray{k}", b, bend=0.03 * lean, share=f"ray{k}")
        # the crescent: an ivory band, wide over the back, narrow at its horns, closed behind and in front
        t = np.linspace(8, 172, 19)
        half = 0.085 + 0.075 * np.sin(np.radians(t)) ** 1.5
        prof = []
        for q, o in ((-1.0, 0.03), (-0.75, 0.19), (0.0, 0.215), (0.75, 0.17), (1.0, 0.0)):
            prof.append([self.fan(a, self.BAND + h * q, o)[0] for a, h in zip(t, half)])
        prof = np.array(prof)
        self.st.grid("crescent", prof, "ivory", "cres", b, "Promienie", inside=self.HUB + V(0, 0.8, -6), dens=1.1)
        f = np.array([[self.fan(a, self.BAND + h * q, o)[0] for a, h in zip(t[::2], half[::2])] for q, o in ((-1.0, 0.03), (0.0, -0.09), (1.0, 0.0))])
        self.st.grid("crescentin", f, "ivory", "cres", b, "Promienie", inside=self.HUB + V(0, 0.8, 6), dens=0.6)
        for sd, a in ((1, 8), (-1, 172)):
            p, d, back = self.fan(a, self.BAND, 0.10)
            self.disc(f"horn{sd}", p, back + V(sd * 0.35, 0, 0), 0.155, "boss", b, "Promienie", dome=0.045)
            self.st.pieces[-1].share = "boss"
            self.st.pieces[-1].slot = "sungold"

    def small_sun(self, name, p, n, r, bind, part, up=V(0, 1, 0), n_rays=10, ln=0.17):
        """A boss with short blades round it: the sunburst's echo on hips, shoulders."""
        n = unit(n)
        u = unit(np.asarray(up) - n * (np.asarray(up) @ n))
        x = np.cross(u, n)
        for i in range(n_rays):
            a = 2 * math.pi * i / n_rays
            d = unit(x * math.sin(a) + u * math.cos(a) - n * 0.10)
            self.spike(f"{name}r{i}", p + d * r * 0.8 + n * 0.02, d, unit(n - d * (n @ d)), r * 0.2 + ln * (1.0 if i % 2 == 0 else 0.62), 0.105, bind, part)
        self.disc(name, p, n, r, "boss", bind, part, up=u, dome=0.05)
        self.st.pieces[-1].share, self.st.pieces[-1].slot = "boss", "sungold"

    @staticmethod
    def bending(low, high, y0, y1, most=1.0):
        """Rigid below y0, going over to the skin's own weights up to y1."""
        def f(pos):
            k = smooth(y0, y1, pos[:, 1])[:, None] * most
            return low(pos) * (1 - k) + high(pos) * k
        f.keep = high.keep
        return f

    # ------------------------------------------------------------------------------------------------ shoulders
    def pauldrons(self):
        """Four ivory lames a shoulder, each bound in gold, each moving with its own part of the leg; the lower edges come to
        a point. Under the last one a pleated white lappet."""
        st = self.st
        for sd in (-1, 1):
            q = np.linspace(-1, 1, 9)
            for k, (yt, yl, z0, z1) in enumerate(self.PAULD):
                z = (z0 + z1) / 2 + (z1 - z0) / 2 * q
                rows = []
                for a, off in ((0.0, 0.13), (0.45, 0.10), (1.0, 0.045)) if k else ((0.0, 0.145), (0.34, 0.15), (0.68, 0.14), (1.0, 0.02)):
                    lo = yl + 0.10 * np.abs(q) ** 1.6 - 0.07 * np.clip(1 - np.abs(q) / 0.5, 0, 1)
                    lo = lo + (0.16 * smooth(0.3, 1.0, q) if k == 0 else 0)
                    hi = yt - (0.0 if k else 0.36) * np.abs(q) ** 2
                    rows.append(self.sh(sd, lo + (hi - lo) * a, z, off + 0.05 * smooth(0.35, 0.8, -q) * (k == 1))[0])  # (clear of the chest flap)
                rows = np.array(rows)
                low = self.even(rows[: 3 if k else 2], sd)
                rows = np.concatenate([low, rows[len(low):]])
                if k == 0:  # clear of the leather behind it, which the gallop pushes up over this corner
                    rows[1:, :, 0] += sd * 0.045 * smooth(-0.1, 0.5, q) * np.array([0.6, 1.0, 1.0])[:, None]
                    # its rear edge closes in on the body, over the end of the grey pad
                    rows[:, -1, 0] = sd * np.minimum(rows[:, -1, 0] * sd, self.sh(sd, rows[:, -1, 1], rows[:, -1, 2], 0.03)[0][:, 0] * sd + 0.02)
                    rows[:, -2, 0] = rows[:, -2, 0] * 0.8 + rows[:, -1, 0] * 0.2
                nn = L.grid_normals(rows, V(sd, 0.2, 0))
                at, n = rows[1, 4], nn[1, 4]
                rows, nn = B.beaded(rows, nn)
                b = self.rigid(at - n * 0.1, self.shoulder_skin if k else self.pads, 40)
                if k == 0:  # its upper edge follows the skin of the grey pad, or the gallop pushes a shard of it through
                    b = self.bending(b, L.surface_bind(st, self.pads, 60), 3.30, 3.72, 0.7)
                st.plate(f"lame{k}{sd}", rows[:, ::-sd], "ivory", "pauld%d" % k, b, "Naramienniki", nn[:, ::-sd], thick=0.055,
                         roll=0.014, sides="blr" if k else "tblr", dens=1.15)
            z = np.linspace(-1.86, -1.10, 13)
            w = np.abs(np.modf(np.arange(13) / 2)[0]) * 2
            r = np.random.default_rng(6)
            rows = np.array([self.sh(sd, y + (j * (0.05 * r.uniform(-1, 1, 13))), z, o + 0.03 * w * j)[0] for y, o, j in ((1.94, 0.085, 1), (2.32, 0.05, 0))])
            mid = rows.reshape(-1, 3).mean(0)
            st.plate(f"lappet{sd}", rows[:, ::-sd], "canvas", "lappet", self.rigid(mid, self.shoulder_skin, 40), "Naramienniki", V(sd, 0, 0), thick=0.02, sides="b", dens=1.0)

    # ------------------------------------------------------------------------------------------------ chest and head
    def breast(self):
        """One broad ivory plate under the beard of the mane, the temple's sun engraved and filled with gold; leather from it to
        the shoulders with two gold studs a side."""
        st = self.st
        a = np.linspace(-74, 74, 17)
        org = V(CX, 0, -1.55)

        def way(aa):
            return np.stack([np.sin(np.radians(aa)), 0 * aa, -np.cos(np.radians(aa))], -1)

        def rad(y):  # the chest's own bumps ironed out along a level line
            r = np.array([max((self.ch(yy + d, x)[0] - org)[[0, 2]] @ w[[0, 2]] for d in (-0.08, 0, 0.08)) for yy, x, w in zip(y, a, way(a))])
            fit = np.polyval(np.polyfit(a, r, 4), a)
            return fit + 0.6 * max(0.0, (r - fit).max())

        def rise(aa):
            return 0.50 * (np.abs(aa) / 80) ** 1.5
        R = rad(2.42 + rise(a))

        def line(aa, dy, off):
            rr = np.interp(aa, a, R) + off
            return org + way(aa) * rr[:, None] + V(0, 1, 0) * (2.42 + rise(aa) + dy)[:, None]
        aa = np.linspace(-74, 74, 17)
        sink = -0.05 + 0.08 * smooth(26, 44, np.abs(aa))  # under the plate it lies deep, or the gallop lifts it through
        st.plate("breaststrap", np.array([line(aa, -0.10 - 0.18 * smooth(66, 48, np.abs(aa)), sink), line(aa, 0 * aa + 0.10, sink)]), "hide", "strap", self.b_chest, "Napiersnik",
                 np.stack([way(aa)] * 2) + V(0, 0.1, 0), thick=0.04, sides="tb")
        aa = np.linspace(-41, 41, 11)
        q = np.abs(aa) / 41
        top, low = 0.21 + 0.13 * q ** 2 - 0.02 * np.exp(-(q / 0.35) ** 2), -0.46 + 0.32 * q ** 1.5
        rows = np.array([line(aa, low + (top - low) * f, 0.075 + 0.035 * math.sin(math.pi * f) + 0.03 * np.exp(-(q / 0.5) ** 2) - 0.03 * (f == 0) + 0.05 * f * smooth(0.45, 0.9, q)) for f in (0, 0.33, 0.67, 1.0)])
        nn = np.stack([way(aa)] * 4) + V(0, 0.05, 0)
        b = self.rigid(line(np.array([0.0]), np.zeros(1), 0.0)[0], self.chest_skin, 40)
        # (its upper corners go partly with the fur under them: rigid, the gallop pushed the beard through)
        b = self.bending(b, L.surface_bind(st, self.chest_skin, 60), 2.55, 2.95, 0.6)
        st.plate("breastplate", rows, "ivory", "breast", b, "Napiersnik", nn, thick=0.06, roll=0.012, dens=1.35)
        p = line(np.array([0.0]), np.array([-0.075]), 0.125)[0]
        self.disc("disc", p, V(0, 0.05, -1), 0.355, "sundisc", b, "Napiersnik", dome=0.075, th=0.045)
        st.pieces[-1].slot = "ivory"
        for sd in (-1, 1):
            for j, x in enumerate((50, 63)):
                p = line(np.array([x * sd * 1.0]), np.zeros(1), 0.045 if j == 0 else 0.095)[0]
                self.disc(f"plaque{sd}{j}", p, way(np.array([x * sd * 1.0]))[0] + V(0, 0.1, 0), 0.10, "boss", self.rigid(p, self.chest_skin, 20), "Napiersnik", th=0.03, dome=0.03, dens=1.0)
                st.pieces[-1].share, st.pieces[-1].slot = "boss", "sungold"

    def mask(self):
        """An ivory browband with a nose piece, and a small sun that rises over the brow; eyes, ears and mane are free."""
        super().mask()
        st, b = self.st, self.b_head
        for p in st.pieces:
            if p.name == "mask":
                p.slot = "ivory"
        p, n = self.fc(0.80, 0.0, 0.045)
        up = unit(V(0, 1, 0.25) - n * (V(0, 1, 0.25) @ n))
        x = np.cross(up, n)
        for i, a in enumerate((-64, -32, 0, 32, 64)):
            d = unit(up * math.cos(math.radians(a)) + x * math.sin(math.radians(a)))
            self.spike(f"brow{i}", p + d * 0.03 - n * 0.01, d, unit(n - d * (n @ d)), (0.27, 0.32, 0.42, 0.32, 0.27)[i], 0.105, b, "Maska")

    # ------------------------------------------------------------------------------------------------ croup
    def crupper(self):
        """A white cloth over the rump down both thighs, gold border, torn dirty hem; on it three ivory lames over the back and a
        small sun on each hip."""
        st = self.st
        nv, r = 13, np.random.default_rng(11)
        v = np.linspace(-0.02, 1.0, nv)
        for sd in (-1, 1):
            rag = 0.035 * r.uniform(-1, 1, nv)
            fold = np.sin(np.linspace(0, 1, nv) * 5.2 * 2 * math.pi + 0.6)
            rows, F = [], []
            for h, o, am in ((1.0, 0.070, 1.0), (0.90, 0.058, 0.75), (0.74, 0.046, 0.35), (0.50, 0.040, 0.0), (0.24, 0.040, 0.0), (0.0, 0.040, 0.0)):
                hem = 1.06 - 0.10 * smooth(0.7, 1.0, v) + rag * (h == 1.0)
                vv = v - 0.17 * np.exp(-(h * hem / 0.13) ** 2) * smooth(0.6, 1.0, v)  # cut round the root of the tail
                rows.append(self.cr(np.clip(vv, 0, 1), h * hem * sd, o + 0.045 * am * (0.5 + 0.5 * fold))[0])
                F.append(np.clip(fold * am * 0.8, -1, 1))
            P0 = np.array(rows)
            N = L.grid_normals(P0, V(sd, 0.6, 0.3))
            st.plate(f"cloth{sd}", P0[:, ::sd], "canvas", "cloth", self.b_croup, "Zad", N[:, ::sd], thick=0.03, sides="blr", share="cloth",
                     fold=np.pad(np.array(F)[:, ::sd], ((1, 0), (1, 1)), mode="edge"), dens=1.05)
            # tatters under the hem: uneven strips, some gone
            x = np.sort(np.concatenate([np.linspace(0, nv - 1, 19), r.uniform(0.5, nv - 1.5, 4)]))
            at = lambda A: np.stack([np.interp(x, np.arange(nv), A[:, k]) for k in range(3)], -1)  # noqa: B023,E731
            top, dn = at(P0[0] - N[0] * 0.012), at(unit(P0[0] - P0[1]))
            ln = np.where(np.arange(len(x)) % 2 == 0, r.uniform(0.0, 0.03, len(x)), r.uniform(0.05, 0.17, len(x)))
            tip = top + dn * ln[:, None]
            st.grid(f"tatter{sd}", np.array([tip, top + 0 * dn])[:, ::sd], "canvas", "tatter", self.b_croup, "Zad", inside=P0.reshape(-1, 3).mean(0) - V(sd, 0, 0) * 5, uv="norm", share="tatter", dens=0.8)
            p, n = self.cr(0.46, 0.665 * sd, 0.085)
            self.small_sun(f"hipsun{sd}", p, n, 0.165, self.rigid(p, self.croup_skin, 24), "Slonca", ln=0.19)
        t = np.linspace(-1, 1, 15)
        for k in range(3):
            v0 = 0.05 + 0.225 * k
            wd = (0.50, 0.545, 0.52)[k]
            rows, nn = [], []
            for a, off in ((1.0, 0.150), (0.5, 0.115), (0.0, 0.070)):
                vv = v0 + 0.32 * a + 0.05 * a * np.clip(1 - np.abs(t) / 0.3, 0, 1) * (k < 2) - 0.05 * np.abs(t) ** 3 * a - (0.10 * np.exp(-(t / 0.16) ** 2) * a if k == 2 else 0)
                p, n = self.cr(np.minimum(vv, 1.0), t * wd, off)
                rows.append(p)
                nn.append(n)
            st.plate(f"crup{k}", np.array(rows), "ivory", "rump%d" % k, self.b_croup, "Zad", np.array(nn), thick=0.05, roll=0.012, sides="blr", dens=1.15)

    # (the front ones stand 0.045 further off than on the desert lion: in the trot and the gallop the fur of the shin covered them)
    GREAVE = {True: ((0.22, 0.100), (0.50, 0.090), (0.78, 0.075)), False: DesertLion.GREAVE[False]}

    def greaves(self):
        """Ivory greaves; on the front pair a gold sun rises over the knee, its points cut out of the plate."""
        super().greaves()
        st = self.st
        for sd in (-1, 1):
            g = next(p for p in st.pieces if p.name == f"greave{sd}True")
            q = np.linspace(-1, 1, 9)
            # columns 1..9 of the plate are its nine angles, the outer two its turned-in sides; row -2 the rim, -1 its inner edge
            rim, inn = (np.array([[np.interp(4 + 1.75 * x, np.arange(9), [(v.x, v.z, -v.y)[c] for v in g.rows[k][1:10]]) for c in range(3)] for x in q]) for k in (-2, -1))
            leg = unit(V(0.02 * sd, 1.11, 0.15))
            out = unit((rim - inn) * [1, 0, 1])
            ln = np.array([0.20, 0.08, 0.29, 0.10, 0.42, 0.10, 0.29, 0.08, 0.20])[:, None]
            d = leg * math.cos(self.CROWN_LEAN) - out * math.sin(self.CROWN_LEAN)
            foot = rim + (inn - rim) * 0.16 - leg * 0.012
            rows = np.array([foot, foot + d * (0.012 + ln * 0.45) + out * 0.012, foot + d * (0.012 + ln)])
            nn = np.stack([out * math.cos(self.CROWN_LEAN) + leg * math.sin(self.CROWN_LEAN)] * 3)
            b = st.binds[id(g)]
            st.plate(f"greavetop{sd}", rows, "sungold", "crown", b, "Nagolenniki", nn, thick=0.065, sides="tlr", share="crown", dens=1.3)
            st.pieces[-1].flat = True
            st.grid(f"greavetopin{sd}", rows - nn * 0.065, "sungold", "tread", b, "Nagolenniki", inside=rows.reshape(-1, 3).mean(0) + out[4] * 6, uv="norm", share="crownin", dens=0.6)

    CROWN_LEAN = math.radians(10)  # to the leg

    def stirrups(self):
        """The base's, but the side plates are a fifth narrower and a small sun sits on the outer one."""
        super().stirrups()
        f = self.TOES
        for p in self.st.pieces:
            if p.name.startswith("eye"):  # too small for a painted rim
                p.style = "nail"
            if p.name.startswith("wall"):
                m = -1 if p.name.replace("wallin", "").replace("wall", "").startswith("-1") else 1
                d = L.vec((f[0] * m, 0, f[2]))
                for row, k in zip(p.rows, (0.80, 0.80, 0.80, 0.90)):
                    at = [q.dot(d) for q in row]
                    mid = (min(at) + max(at)) / 2
                    for q, x in zip(row, at):
                        q += d * ((k - 1) * (x - mid))
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            ac = V(-f[2], 0, f[0])
            p = (self.TREAD + ac * (0.035 + 0.300) + f * 0.222 + V(0, 0.20, 0)) * m
            self.disc(f"wallsun{sd}", p, unit(ac + V(0, 0.38, 0)) * m, 0.088, "boss", self.b_saddle, "Strzemiona", dome=0.03, th=0.022, dens=1.0)
            self.st.pieces[-1].share, self.st.pieces[-1].slot = "boss", "sungold"

    def girth(self):
        """The base's band, but its rear edge goes in under the flap: it stood out behind the stirrup as a loose pointed ear."""
        super().girth()
        p = next(p for p in self.st.pieces if p.name == "girth")
        for row, k in ((3, 0.10), (4, 0.05), (2, 0.025)):
            for q in p.rows[row]:
                q.x -= math.copysign(k * float(smooth(2.54, 2.72, q.z) * smooth(3.20, 3.05, q.z)), q.x)

    def fitted(self, baked, frames):
        b, names = baked, [p.name for p in self.st.pieces]
        idx = lambda n: np.nonzero(b.piece == names.index(n))[0]  # noqa: E731
        for i, n in enumerate(names):  # the shin is one bone: a trace of the paw's bones made the front greaves lag behind it
            if n.startswith("gr") and "True" in n or n.startswith("greavetop"):
                k = b.piece == i
                one = np.zeros(b.W.shape[1])
                one[b.W[k].sum(0).argmax()] = 1
                b.W[k] = one
        for sd in (-1, 1):
            self.rise_over(b, frames, f"lame0{sd}", f"gusset{sd}")
            g = idx("girth")  # the buckle sits on one spot of the finished band and goes with it
            for n in (f"girthb{sd}", f"girthb{sd}t"):
                if n in names:
                    k = idx(n)
                    if n == f"girthb{sd}":
                        near = g[np.argsort(((b.rest[g] - b.rest[k].mean(0)) ** 2).sum(1))[:4]]
                    b.W[k] = b.W[near].mean(0)
        L.set_points(b.ob, b.rest)

    def rise_over(self, b, frames, top, under, gap=0.014, most=0.085, rounds=8):
        """Lifts a plate where, in any pose, the leather or the skin that belongs under it would come out over it."""
        m, names = self.st.m, [p.name for p in self.st.pieces]
        me = b.ob.data
        me.calc_loop_triangles()
        tri = np.array([tuple(q.vertices) for q in me.loop_triangles])
        T = tri[(b.piece[tri[:, 0]] == names.index(top)) & ~b.turned[tri].any(1)]
        U = tri[b.piece[tri[:, 0]] == names.index(under)]
        sd = np.sign(b.rest[T[0, 0], 0])
        skin = (self.coat | self.pads) & ((m.pos[:, 0] - CX) * sd > 0.6) & (m.pos[:, 1] > 3.0) & (m.pos[:, 1] < 4.0) & (m.pos[:, 2] < -0.7) & (m.pos[:, 2] > -2.1)
        S = m.faces[skin[m.faces].all(1)]
        own = np.nonzero(b.piece == names.index(top))[0]
        start, first = b.rest[own].copy(), 0.0
        for r in range(rounds):
            need = {}
            for _, f in frames:
                G, B0 = (L.pose_points(m, f, b.rest, b.W), L.pose_points(m, f, m.pos, m.W)) if f else (b.rest, m.pos)
                bv = L.BVHTree.FromPolygons(G.tolist(), T.tolist())
                for q in np.vstack([G[np.unique(U)], G[U].mean(1), B0[np.unique(S)], B0[S].mean(1)]):
                    at, n, i, dist = bv.find_nearest(L.Vector(q.tolist()), 0.20)
                    if at is None:
                        continue
                    c = np.cross(G[T[i, 1]] - G[T[i, 0]], G[T[i, 2]] - G[T[i, 0]])
                    c = unit(c * (np.sign(c[0]) or 1) * sd)
                    h = float((q - np.array(at)) @ c)
                    if h > -gap and abs(h) > 0.8 * dist:
                        for v in T[i]:
                            need[int(v)] = max(need.get(int(v), 0), h + gap)
            worst = max(need.values(), default=0)
            first = first or worst
            if worst < 0.004:
                break
            add = np.zeros(len(own))
            for v, h in need.items():
                add = np.maximum(add, h * np.exp(-(np.linalg.norm(b.rest[own] - b.rest[v], axis=1) / 0.16) ** 2))
            b.rest[own] += add[:, None] * unit(V(sd, 0.25, 0))
            off = b.rest[own] - start
            ln = np.linalg.norm(off, axis=1)
            b.rest[own] = start + off * np.minimum(1, most / np.maximum(ln, 1e-9))[:, None]
        print(f"rise {top}: over it %.3f -> %.3f" % (first, worst), flush=True)

    def finish(self, paths):
        """One gold everywhere: what is painted gold on an ivory plate gets the metal and the gloss of the blades."""
        from PIL import Image
        col, mr = (np.asarray(Image.open(p).convert("RGB"), np.float32) / 255 for p in (paths[0], paths[2]))
        mr = mr.copy()
        on = np.zeros(col.shape[:2], bool)
        for p in self.st.pieces:
            if p.slot in ("ivory", "sungold"):
                x, y, w, h = p.rect
                on[max(0, y - 4):y + h + 4, max(0, x - 4):x + w + 4] = True
        sat = (col[..., 0] - col[..., 2]) / np.maximum(col[..., 0], 1e-3)
        k = K.blur((smooth(0.44, 0.58, sat) * smooth(0.20, 0.42, col[..., 0]) * on).astype(np.float32), 0.8)
        r, m = K.SLOT_PROPS["sungold"][:2]
        mr[..., 1] = mr[..., 1] * (1 - k) + (r + 0.05 * (1 - smooth(0.5, 0.9, col[..., 0]))) * k
        mr[..., 2] = mr[..., 2] * (1 - k) + m * k
        Image.fromarray((np.clip(mr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(paths[2])

    def signature(self):
        self.sunburst()  # first: pieces that share a canvas take the size of the first one, and the long blades need it
        self.pauldrons()
        self.breast()
        self.mask()
        self.greaves()
        self.crupper()

    def build(self):
        st = super().build()
        # the camel saddle's cross goes; what is painted as ivory or gold gets that material
        st.pieces = [p for p in st.pieces if not p.name.startswith("cross")]
        for p in st.pieces:
            if p.name.startswith("rug"):  # its upper rows go in under the flap, or they look out over the flap's edge
                for row, k in ((-1, 0.10), (-2, 0.045)):
                    for q in p.rows[row]:
                        q.x -= math.copysign(k, q.x)
            if p.name.startswith(("flap", "rug")):  # the front corner lies in to the body, behind the boot
                for row in p.rows:
                    for q in row:
                        q.x -= math.copysign((0.05 if p.name.startswith("flap") else 0.09) * smooth(-0.06, -0.28, -q.y) * smooth(3.25, 3.0, q.z), q.x)
                        if p.name.startswith("rug"):  # its upper front corner is cut back: it came out through the girth
                            q.y -= 0.22 * smooth(0.0, -0.30, -q.y) * smooth(2.60, 2.75, q.z)
            if p.name.startswith("chestflap"):  # the upper edge of the chest's leather lies in under the mane
                for row in p.rows:
                    for q in row:
                        q.x -= math.copysign(0.12 * smooth(3.22, 3.48, q.z), q.x)
            if p.style in ("cantle", "pommel", "greave"):
                p.slot = "ivory"
            elif p.slot in ("brassp", "nail"):
                p.slot = "sungold"
        return st


CLOSE = [("zad", 150, 28, (0.1, 3.2, 1.5), 3.4), ("tarcza promieni od tylu", 170, 22, (0.08, 4.7, -1.0), 5.0), ("maska", 30, 10, (0, 4.4, -2.3), 2.8),
         ("naramiennik", 75, 10, (1.0, 2.8, -1.5), 2.3), ("siodlo i strzemie", 90, 14, (0.6, 3.5, 0.2), 2.6),
         ("strzemie od przodu", 40, 14, (1.0, 3.2, -0.3), 1.9), ("napiersnik", 10, 4, (0.08, 2.5, -2.4), 2.4),
         ("nagolennik", 60, 10, (0.9, 0.9, -1.5), 1.8)]

if __name__ == "__main__":
    B.run(SunLion, styles, "gear_mountskin_lion_sun", "Grzywa Slonca", "art/mounts/gear/gear_mountskin_lion_sun.glb", "v3", icon=7.3, close=CLOSE, beside="przy promieniach")
