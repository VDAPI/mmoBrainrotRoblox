"""Grzywa Slonca (postac.lew_slonce, mountskin_lion_sun): the lion that guards the temple. Ivory lamellar edged with
gold, a white cloth with a worn hem, dark leather. Signature: a broken half-disc of hammered gold blades that stands on a
crescent behind the mane, so it is seen over and beside the rider from the player's camera.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I lew_slonce.py --variant v1 --out DIR [--only sheet,close,...] [--fast]

Variants: v1a = slender blades with air between them, straight and flaming in turn; v1b = broad blades that overlap like a
beaten shield torn into strips. v1 = the finished one. Saddle, girth and stirrups come from lew_baza.py."""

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

GOLD, GOLD_D, GOLD_E, GROOVE = "#C6923A", "#8A5E22", "#F6DD98", "#24160A"
IVORY, IVORY_D, IVORY_E = "#DDD1B4", "#A48C64", "#F7F0DD"
CLOTH, THREAD, AMBER = "#E4DDCB", "#BE8D37", "#FFD86A"

for _s, _p in (("sungold", (0.40, 0.62, 0.0, 0.0)), ("ivory", (0.50, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p


# ---------------------------------------------------------------------------------------------------------- painters
def lay_gilt(col=GOLD, seed=1, dark=0.30):
    """Clean gold sheet: one tone with soft wide light, tarnish only as fine grain. No streaks, no smears."""
    def f(cv):
        r = np.random.default_rng(seed + 700)
        n = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.20), r)
        q = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.025), r)
        cv.img = (np.broadcast_to(P.hexf(col), cv.img.shape) * (1 + 0.07 * n + 0.05 * q)[..., None]).astype(np.float32)
        cv.img = L.mix(cv.img, GOLD_D, dark * smooth(0.25, 0.9, n + 0.3 * q))
        size = 0.075  # hammer marks: the nearest of jittered points
        gx, gy = np.floor(cv.su / size), np.floor(cv.sv / size)
        best = np.full(cv.img.shape[:2], 9.0)
        by = np.zeros_like(best)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                a, b = gx + i, gy + j
                h = [np.modf(np.abs(np.sin(a * 127.1 + b * 311.7 + e + seed) * 43758.5))[0] - 0.5 for e in (0.0, 74.7)]
                x, y = cv.su / size - a - 0.5 - 0.7 * h[0], cv.sv / size - b - 0.5 - 0.7 * h[1]
                d = np.hypot(x, y)
                by = np.where(d < best, y, by)
                best = np.minimum(best, d)
        cv.mul(1 - 0.22 * by * np.clip(best * 1.6, 0, 1) - 0.10 * smooth(0.5, 0.8, best))
        cv.hgt = 0.12 * n + 0.5 * np.clip(best, 0, 0.8) ** 2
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
        c = P.hexf(GOLD)[None, None] * (0.50 + 0.66 * round_ + 0.06 * n)[..., None]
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


def gilt(seed, layers=(), col=GOLD, rim=0.0, dens=1.0):
    lay = [lay_gilt(col, seed), L.lay_dents(3, seed, (0.04, 0.09), 0.14)] + list(layers)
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


def lay_ray(seed=1, k=7):
    """A blade beaten out of sheet: two clean bevels in different light, a sharp ridge, a groove cut along each edge, a few
    hammer facets across, dark only at the root."""
    def f(cv):
        r = np.random.default_rng(seed)
        u, v = (cv.U - 0.5) * 2, cv.V
        half = np.interp(v, np.linspace(0, 1, 5), (0.80, 1.0, 0.74, 0.40, 0.03)) * cv.W / 2  # the blade's true half width there
        lum = cv.img.mean(2, keepdims=True) / max(1e-4, float(cv.img.mean()))
        t = r.uniform(-1, 1, (2, k + 3))
        bow = v * k + 0.45 * np.abs(u)
        i = np.clip(np.floor(bow).astype(int), 0, k + 1)
        tone = np.where(u > 0, t[0][i], t[1][i])
        base = np.where(u > 0, 1.12, 0.70) + 0.055 * tone
        cv.img = (P.hexf("#DE9A34" if seed != 6 else "#A8702A")[None, None] * lum ** 0.4 * base[..., None]).astype(np.float32)
        g = np.abs(bow - np.round(bow))
        cv.mul(1 - 0.15 * np.exp(-(g / 0.045) ** 2) * (np.abs(u) < 0.80))
        d = (1 - np.abs(u)) * half  # studs from the edge
        w = np.maximum(half * 0.17, 0.004)
        cv.img = L.mix(cv.img, "#5A2C0A", np.exp(-((d - w * 1.35) / np.minimum(0.0095, half * 0.10)) ** 2) * 0.80)
        cv.img = L.mix(cv.img, "#FFDF96", smooth(w, w * 0.6, d) * 0.60)
        cv.img = L.mix(cv.img, "#FFE09A", np.exp(-(np.abs(u) * half / 0.011) ** 2) * 0.70)
        cv.img = L.mix(cv.img, "#2C1A0B", smooth(0.20, 0.02, v) * 0.75)
        cv.hgt = 0.10 * tone - 0.45 * np.exp(-((d - w) / 0.0075) ** 2)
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
    st["boss"] = gilt(51, [lay_emblem(0, 0.5, 0.20, col="#E0B053", rays=10)], rim=0.040)
    st["sundisc"] = ivory(55, [lay_emblem(0, 0.5, 0.255)], w=0.045, start=0.045, cracks=3, dens=1.4)
    st["face"] = ivory(52, [lay_line(lambda cv: np.abs(cv.su) - 0.045, 0.008, 0.010, 0.7)], w=0.040, start=0.055, dens=1.4, cracks=4)
    st["greave"] = ivory(53, [lay_hoops()], w=0.05, bottom=0.060, top=0.050, start=0.125, sides=False)
    st["cres"] = ivory(54, [lay_beads()], w=0.055, cracks=9)
    for k in range(4):
        st["ray%d" % k] = gilt(60 + k, [lay_ray(k + 3)], col="#DCA845" if k != 3 else "#A97A30", dens=1.2)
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
    st["stirrup"] = gilt(20, [lay_line(lambda cv: rim_d(cv) - 0.040, 0.008, 0.010)], rim=0.0)
    st["tread"] = gilt(21, col=GOLD_D)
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


def lay_hoops(at=(0.42, 0.62)):
    def f(cv):
        for v in at:
            d = cv.sv - v * cv.H
            cv.img = L.mix(cv.img, GROOVE, np.exp(-(d / 0.009) ** 2) * 0.85)
            cv.img = L.mix(cv.img, GOLD, smooth(0.034, 0.030, np.abs(d - 0.044)))
            cv.img = L.mix(cv.img, GOLD_E, np.exp(-((d - 0.048) / 0.010) ** 2) * 0.8)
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
    GIRTH_BUCKLE = (2.33, 0.165, 0.022)

    def __init__(self, variant):
        super().__init__(variant)
        self.kind = variant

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

    def blade(self, name, p, d, back, ln, w, style, bind, part="Promienie", wave=0.0, bend=0.0, snap=False, keel=0.045, share=None):
        """One blade: two bevelled faces that meet in real edges, so it shows from both sides. bend: its tip toward the tail,
        in studs; snap: broken off, the end ragged."""
        s = np.array([0.0, 0.20, 0.48, 0.76, 1.0])
        wd = np.array([0.80, 1.0, 0.74, 0.40, 0.0]) if not snap else np.array([0.80, 1.0, 0.86, 0.74, 0.62])
        side = unit(np.cross(d, back))
        c = np.array([p + d * ln * q + side * wave * math.sin(q * 2 * math.pi) * (1 - 0.35 * q) + back * bend * q * q for q in s])
        e = side[None] * (w / 2 * wd)[:, None]
        rag = np.zeros((5, 3)), np.zeros((5, 3)), np.zeros((5, 3))
        if snap:
            rag[0][4], rag[1][4], rag[2][4] = d * 0.05, -d * 0.10, d * 0.13
        h = keel * np.array([0.7, 1.0, 0.9, 0.6, 0.15 if snap else 0.0])[:, None]
        for f in (1, -1):
            rows = np.stack([c - e + rag[0], c + back * h * f + rag[1], c + e + rag[2]], 1)
            self.st.grid(f"{name}{'f' if f > 0 else 'b'}", rows, "sungold", style, bind, part, uv="norm", share=share, inside=c.mean(0) - back * f * 6, dens=1.5)
            self.st.pieces[-1].flat = True  # beaten facets, a hard ridge

    # angle, length from the hub, width, style, flame, bend back, kind of end
    SLIM = [(16, 2.42, .20, 0), (27, 2.02, .17, 1), (37, 2.62, .23, 0), (47, 2.10, .17, 1), (57, 2.70, .22, 2), (67, 2.12, .17, 1), (78, 2.66, .23, 0),
            (90, 2.20, .18, 1), (101, 2.72, .23, 2), (112, 2.14, .17, 1), (123, 2.36, .24, 4), (133, 2.12, .17, 1), (143, 2.66, .23, 0), (153, 2.02, .17, 1), (164, 2.46, .20, 2)]
    BROAD = [(13, 2.62, .42, 0), (25, 3.12, .52, 2), (37, 2.52, .46, 0), (49, 3.18, .55, 2), (61, 2.42, .46, 0), (74, 2.80, .50, 2), (87, 2.36, .46, 0),
             (99, 2.74, .50, 2), (111, 2.38, .46, 0), (122, 3.02, .54, 2), (133, 2.05, .48, 4), (144, 3.16, .55, 2), (156, 2.52, .46, 0), (168, 2.80, .44, 2)]

    def sunburst(self):
        """Blades of different length on an ivory crescent that lies over the rear of the mane."""
        b = self.rigid(V(CX, 4.35, -1.05), self.neck_skin, 60)
        broad = self.kind != "v1a"
        r = np.random.default_rng(4)
        for i, (deg, R, w, k) in enumerate(self.BROAD if broad else self.SLIM):
            deg = deg + r.uniform(-1.6, 1.6)
            layer = (0.045 if i % 2 else -0.045) if broad else (0.0 if k == 1 else 0.03)
            p, d, back = self.fan(deg, 0.98, layer)
            flame = k == 1 and not broad
            self.blade(f"ray{i}", p, d, back, R - 0.98, w, "ray%d" % (0 if k == 4 else k), b, wave=0.055 if flame else 0.0,
                       bend=r.uniform(-0.03, 0.10) if k != 4 else 0.02, snap=k == 4, share="ray%d" % (0 if k == 4 else k))
        # a second, darker row behind, in the gaps
        if not broad:
            for i, deg in enumerate(np.arange(21.5, 160, 10.6)):
                p, d, back = self.fan(deg, 0.98, -0.05)
                self.blade(f"rayb{i}", p, d, back, 0.72 + 0.10 * (i % 3), 0.17, "ray3", b, share="ray3", keel=0.03)
        # the crescent: an ivory band, wide over the back, narrow at its horns, closed behind and in front
        t = np.linspace(8, 172, 19)
        half = 0.085 + 0.075 * np.sin(np.radians(t)) ** 1.5
        prof = []
        for q, o in ((-1.0, 0.0), (-0.75, 0.10), (0.0, 0.125), (0.75, 0.10), (1.0, 0.0)):
            prof.append([self.fan(a, 1.10 + h * q, o)[0] for a, h in zip(t, half)])
        prof = np.array(prof)
        nn = L.grid_normals(prof, V(0, 0.2, 1))
        self.st.grid("crescent", prof, "ivory", "cres", b, "Promienie", inside=self.HUB + V(0, 0.8, -6), dens=1.1)
        f = np.array([[self.fan(a, 1.10 + h * q, o)[0] for a, h in zip(t[::2], half[::2])] for q, o in ((-1.0, 0.0), (0.0, -0.09), (1.0, 0.0))])
        self.st.grid("crescentin", f, "ivory", "cres", b, "Promienie", inside=self.HUB + V(0, 0.8, 6), dens=0.6)
        del nn
        for sd, a in ((1, 8), (-1, 172)):
            p, d, back = self.fan(a, 1.10, 0.05)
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
            self.blade(f"{name}r{i}", p + d * r * 0.8 + n * 0.02, d, unit(n - d * (n @ d)), r * 0.2 + ln * (1.0 if i % 2 == 0 else 0.62), 0.105, "ray2", bind, part, keel=0.022, share="ray2")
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
                if k == 0:  # its rear edge closes in on the body, over the end of the grey pad
                    rows[:, -1, 0] = sd * np.minimum(rows[:, -1, 0] * sd, self.sh(sd, rows[:, -1, 1], rows[:, -1, 2], 0.03)[0][:, 0] * sd + 0.02)
                    rows[:, -2, 0] = rows[:, -2, 0] * 0.8 + rows[:, -1, 0] * 0.2
                nn = L.grid_normals(rows, V(sd, 0.2, 0))
                at, n = rows[1, 4], nn[1, 4]
                rows, nn = B.beaded(rows, nn)
                b = self.rigid(at - n * 0.1, self.shoulder_skin if k else self.pads, 40)
                if k == 0:  # its upper edge follows the skin of the grey pad, or the gallop pushes a shard of it through
                    b = self.bending(b, L.surface_bind(st, self.pads, 60), 3.30, 3.72, 0.7)
                st.plate(f"lame{k}{sd}", rows[:, ::-sd], "ivory", "pauld%d" % k, b, "Naramienniki", nn[:, ::-sd], thick=0.055,
                         roll=0.014, sides="blr", dens=1.15)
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
        st.plate("breaststrap", np.array([line(aa, -0.10 - 0.18 * smooth(66, 48, np.abs(aa)), 0.03), line(aa, 0 * aa + 0.10, 0.03)]), "hide", "strap", self.b_chest, "Napiersnik",
                 np.stack([way(aa)] * 2) + V(0, 0.1, 0), thick=0.04, sides="tb")
        aa = np.linspace(-41, 41, 11)
        q = np.abs(aa) / 41
        top, low = 0.33 + 0.06 * q ** 2 - 0.10 * np.exp(-(q / 0.35) ** 2), -0.46 + 0.32 * q ** 1.5
        rows = np.array([line(aa, low + (top - low) * f, 0.075 + 0.035 * math.sin(math.pi * f) + 0.03 * np.exp(-(q / 0.5) ** 2) - 0.03 * (f == 0)) for f in (0, 0.33, 0.67, 1.0)])
        nn = np.stack([way(aa)] * 4) + V(0, 0.05, 0)
        b = self.rigid(line(np.array([0.0]), np.zeros(1), 0.0)[0], self.chest_skin, 40)
        st.plate("breastplate", rows, "ivory", "breast", b, "Napiersnik", nn, thick=0.06, roll=0.012, dens=1.35)
        p = line(np.array([0.0]), np.array([-0.075]), 0.125)[0]
        self.disc("disc", p, V(0, 0.05, -1), 0.355, "sundisc", b, "Napiersnik", dome=0.075, th=0.045)
        st.pieces[-1].slot = "ivory"
        for sd in (-1, 1):
            for j, x in enumerate((50, 63)):
                p = line(np.array([x * sd * 1.0]), np.zeros(1), 0.045)[0]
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
            self.blade(f"brow{i}", p + d * 0.03 - n * 0.01, d, unit(n - d * (n @ d)), (0.27, 0.32, 0.42, 0.32, 0.27)[i], 0.105, "ray0", b, "Maska", keel=0.022, share="ray0")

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
    B.run(SunLion, styles, "gear_mountskin_lion_sun", "Grzywa Slonca", "art/mounts/gear/gear_mountskin_lion_sun.glb", "v1", close=CLOSE, beside="przy promieniach")
