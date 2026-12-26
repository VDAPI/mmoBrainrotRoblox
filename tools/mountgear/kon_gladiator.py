"""Rzad Gladiatora (postac.kon_gladiator, mountskin_gladiator): the horse of an arena champion, fought in and mended.
Signature, from behind: a round studded shield with the arena's crossed swords, strapped over the dock of the tail and turned up to the
camera, two trophy javelins with red tufts crossed under it; below them a guard of overlapping leather pteruges with brass tips that swing over the
thighs. (A shield standing up behind the cantle, v1b, goes through every cape: README, "What hangs under a cape". Over the dock it is
behind the capes while the horse stands and under them in the gallop.)
Small things: a dented brass chamfron under a red horsehair crest, victory notches cut into the breast strap between its medals, bound
legs, the wooden sword of a freed gladiator, an oil flask, a gladiator's helmet tooled in the flaps, patches, sand in every lower edge.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I kon_gladiator.py --variant v3 --out DIR [--only sheet,close,...] [--fast]

The haunch surface (`haunch`, `on`, `hind_bind`) is that of kon_kosc.py (the ivory set), whose net hung on it."""

import math
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
from kon_baza import K, P, ZL, base_styles, lay_light_rim, lay_tooled, leather, run, steel  # noqa: E402
from kon_kupiec import Merchant, cloth, lay_patch, lay_road_dust, lay_wood, noise  # noqa: E402
from kon_laki import disc_of  # noqa: E402  (importing it also turns on the round pictures, `disc_uv`)

HIDE, HIDE_L, HIDE_D, WORN = "#3A2A18", "#5B4024", "#21170D", "#94703F"
RUST, RUST_L, RUST_D = "#7A2E1E", "#9A4A30", "#421810"
BRASS, BRASS_L, BRASS_D = "#9E7C44", "#DBBE82", "#4C381E"
SAND, HAIR = "#B79C6C", "#8C2A1C"
COAT, HORSE = (0x5A, 0x3E, 0x24), (0x6B, 0x4A, 0x2B)  # Data/Cosmetics mountskin_gladiator base; Data/Mounts mount_horse base
VARIANT = "v3"

for _s, _p in (("brass", (0.50, 0.62, 0.0, 0.0)), ("shield", (0.66, 0.0, 0.0, 0.0)), ("hair", (0.70, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p


def dense(path, k=6):
    """The middle line of a bent piece in small steps: which way a face looks is read from the nearest point of it."""
    path = np.asarray(path, float)
    i = np.arange(len(path))
    q = np.linspace(0, len(path) - 1, (len(path) - 1) * k + 1)
    return [L.vec(p) for p in np.stack([np.interp(q, i, path[:, j]) for j in range(3)], -1)]


# ---------------------------------------------------------------------------------------------------------- paint
def rect_edge(cv):
    return np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge if not cv.closed else 9.0)


def lay_brass(seed=1, dents=6, scratches=14, dirt=0.55):
    """Old hammered brass: brown in the hollows, dents with a lit lip, sword scratches, pale where it is touched."""
    def f(cv):
        r = np.random.default_rng(seed)
        n, m, g = noise(cv, 0.14, seed), noise(cv, 0.035, seed + 1), noise(cv, 0.012, seed + 2)
        cv.img = L.mix(cv.img, BRASS_D, np.clip(dirt * (0.42 - n) + 0.20 * m, 0, 0.72))
        cv.img = L.mix(cv.img, BRASS_L, np.clip(n - 0.35, 0, 1) * 0.45)
        cv.mul(1 + 0.06 * g)
        cv.hgt = cv.hgt + 0.10 * m
        if dents:
            L.lay_dents(dents, seed, size=(0.04, 0.10), amount=0.42)(cv)
        for _ in range(scratches):
            x, y, a, ln = r.uniform(-cv.W / 2, cv.W / 2), r.uniform(0, cv.H), r.uniform(0, math.pi), r.uniform(0.05, 0.16)
            u, v = (cv.su - x) * math.cos(a) + (cv.sv - y) * math.sin(a), -(cv.su - x) * math.sin(a) + (cv.sv - y) * math.cos(a)
            k = np.exp(-(v / 0.0045) ** 2) * (np.abs(u) < ln / 2)
            cv.img = L.mix(cv.img, BRASS_L, k * 0.75)
            cv.mul(1 - 0.40 * np.exp(-((v - 0.008) / 0.005) ** 2) * (np.abs(u) < ln / 2))
            cv.hgt = cv.hgt - 0.5 * k
        d = rect_edge(cv)
        cv.img = L.mix(cv.img, BRASS_L, np.exp(-np.clip(d, 0, None) / 0.012) * np.clip(0.5 + m, 0, 1) * 0.7)
    return f


def rivets(cv, d, s, off, step, r=0.020, col=BRASS_L):
    """Domed nails along `d` = off, `s` runs along the edge."""
    x = (np.modf(s / step + 50)[0] - 0.5) * step
    q = np.hypot(x, d - off)
    k = 1 - smooth(r - 0.004, r + 0.002, q)
    cv.mul(1 - 0.55 * np.exp(-((q - r - 0.007) / 0.008) ** 2))
    cv.img = L.mix(cv.img, BRASS, k)
    cv.img = L.mix(cv.img, col, k * np.exp(-(np.hypot(x + r * 0.3, d - off - r * 0.35) / (r * 0.5)) ** 2) * 0.9)
    cv.hgt = cv.hgt + 1.5 * k


def lay_strip(seed=1, dust=0.0):
    """One tongue of thick hide (V 0 = its tip): a cut edge worn pale, a stitched line, a groove down the middle, creases where it bends."""
    def f(cv):
        n, m = noise(cv, 0.09, seed), noise(cv, 0.02, seed + 1)
        cv.mul(0.86 + 0.26 * n + 0.08 * m)
        x = np.abs(np.modf(cv.U * 2)[0] - 0.5) * 2 if cv.closed else np.abs(cv.U - 0.5) * 2  # 0 in the middle of either face
        cv.img = L.mix(cv.img, WORN, smooth(0.74, 0.92, x) * np.clip(0.45 + 0.6 * n, 0.1, 0.85))
        g = np.exp(-((x - 0.60) / 0.07) ** 2)
        on = np.modf(cv.sv / 0.042 + 40 + seed * 0.3)[0]
        cv.mul(1 - 0.40 * g)
        cv.img = L.mix(cv.img, "#A8895A", g * ((on > 0.25) & (on < 0.75)) * 0.60)
        cr = np.exp(-((np.modf(cv.V * 6 + 0.7 * n + 9)[0] - 0.5) / 0.05) ** 2) * np.clip(n + 0.2, 0, 1)
        cv.mul(1 - 0.30 * cr)
        cv.img = L.mix(cv.img, WORN, np.exp(-((cv.V - 0.45) / 0.18) ** 2) * np.clip(n, 0, 1) * 0.35 * (x < 0.5))
        cv.mul(1 - 0.45 * smooth(0.72, 1.0, cv.V))  # in the shade of what hangs over it
        cv.img = L.mix(cv.img, SAND, np.clip((0.40 - cv.V) * 1.3 + 0.35 * m, 0, 0.75) * dust)
        cv.hgt = cv.hgt - 0.6 * g - 0.4 * cr + 0.5 * (x < 0.55)
    return f


def lay_wool(dust=0.45, seed=1):
    """Coarse rust-red wool: sun-bleached on the crests, darned, sand in the lower edge. (V 0 = the hem.)"""
    def f(cv):
        n, m = noise(cv, 0.20, seed), noise(cv, 0.03, seed + 1)
        cv.img = L.mix(cv.img, RUST_L, np.clip(0.55 * n + 0.15 * m, 0, 0.45))
        cv.img = L.mix(cv.img, RUST_D, np.clip(0.35 - 0.8 * n, 0, 0.45))
        k = np.exp(-np.clip(cv.sv, 0, None) / 0.17)
        cv.img = L.mix(cv.img, SAND, k * np.clip(0.55 + 0.6 * m, 0, 1) * dust)
    return f


def lay_rughem(cv):
    """The flank cloth's hem: a band of hide sewn on with a thick thread, nails far apart."""
    d = cv.sv
    k = 1 - smooth(0.150, 0.158, d)
    n = noise(cv, 0.08, 7)
    cv.mul(1 - 0.45 * np.exp(-((d - 0.170) / 0.014) ** 2))
    cv.img = L.mix(cv.img, HIDE, k * 0.97)
    cv.img = L.mix(cv.img, WORN, k * (np.exp(-((d - 0.143) / 0.010) ** 2) * 0.7 + np.clip(n, 0, 1) * 0.25))
    on = np.modf(cv.su / 0.055 + 50)[0]
    s = np.exp(-((d - 0.118) / 0.008) ** 2) * ((on > 0.2) & (on < 0.75))
    cv.img = L.mix(cv.img, "#B49867", s * 0.75)
    cv.hgt = cv.hgt + 0.9 * k + 0.5 * s
    rivets(cv, d, cv.su, 0.062, 0.235, 0.024)


def lay_bands(cv):
    """Two woven bands along the hem, bleached and rubbed thin: a wave between two lines."""
    n, m = noise(cv, 0.10, 17), noise(cv, 0.02, 18)
    v, k = cv.sv - 0.335, np.zeros_like(cv.sv)
    s = np.modf(cv.su / 0.24 + 40)[0]
    for o in (-0.085, 0.085):
        k = np.maximum(k, np.exp(-((v - o) / 0.010) ** 2))
    k = np.maximum(k, np.exp(-((v - 0.042 * np.sin(2 * math.pi * s)) / 0.012) ** 2))
    cv.img = L.mix(cv.img, "#A98650", k * np.clip(0.60 + 0.45 * n + 0.15 * m, 0.05, 0.85))
    cv.hgt = cv.hgt + 0.4 * k


def _mask(cv, fn, q=5):
    """fn(d, at) draws in the round picture's own radii."""
    from PIL import Image, ImageDraw
    im = Image.new("L", (cv.w * q, cv.h * q), 0)
    x, y = disc_of(cv)[:2]
    x0, x1, y0, y1 = x[0, 0], x[0, -1], y[0, 0], y[-1, 0]

    def at(a, b):
        return (a - x0) / (x1 - x0) * cv.w * q, (b - y0) / (y1 - y0) * cv.h * q
    fn(ImageDraw.Draw(im), at)
    return np.asarray(im.resize((cv.w, cv.h), Image.BOX), np.float32) / 255


def crossed(d, at, s=1.0, t=1.0):
    """The arena's crossed swords: two gladii, points up."""
    for sd in (-1, 1):
        a = math.radians(43) * sd

        def pt(x, y):
            return at(s * (x * t * math.cos(a) + y * math.sin(a)), s * (y * math.cos(a) - x * t * math.sin(a)))
        for q in (((-0.062, -0.30), (0.062, -0.30), (0.072, 0.10), (0.052, 0.30), (0.062, 0.52), (0, 0.76), (-0.062, 0.52), (-0.052, 0.30), (-0.072, 0.10)),
                  ((-0.17, -0.38), (0.17, -0.38), (0.15, -0.29), (-0.15, -0.29)), ((-0.045, -0.60), (0.045, -0.60), (0.045, -0.36), (-0.045, -0.36))):
            d.polygon([pt(*p) for p in q], fill=255)
        c = [pt(0.085 * math.cos(u), -0.65 + 0.085 * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 20)]
        d.polygon(c, fill=255)


def lay_shield(cv):
    """Rust-red hide stretched over boards, the crossed swords in beaten brass, cuts and chips down to the wood, a brass rim."""
    x, y, q, a = disc_of(cv)
    n, m, g = noise(cv, 0.12, 3), noise(cv, 0.03, 4), noise(cv, 0.010, 5)
    r = np.random.default_rng(12)
    cv.img = np.broadcast_to(P.hexf("#7C2E1D"), cv.img.shape).copy()
    cv.mul(0.92 + 0.20 * n + 0.08 * m)
    cv.img = L.mix(cv.img, RUST_D, smooth(0.45, 0.84, q) * 0.60)
    cv.mul(1 - 0.10 * np.exp(-((np.modf(x * 3.2 + 9.5)[0] - 0.5) / 0.035) ** 2))  # the boards under the hide
    big, small = _mask(cv, lambda d, at: crossed(d, at, 1.0, 1.45)), _mask(cv, crossed)
    cv.img = L.mix(cv.img, "#2A0F09", np.clip(K.blur(big, cv.ppu * 0.012) * 1.4, 0, 1) * 0.72)
    cv.img = L.mix(cv.img, "#DDB25A", small * np.clip(0.93 + 0.12 * m, 0, 1))
    cv.img = L.mix(cv.img, "#FBE6AE", small * np.clip(n, 0, 1) * 0.6)
    cv.hgt = cv.hgt + 1.6 * K.blur(small, 1.2)
    for _ in range(15):  # cuts of blades
        u0, v0, w, ln = r.uniform(-0.7, 0.7), r.uniform(-0.7, 0.7), r.uniform(0, math.pi), r.uniform(0.10, 0.42)
        u, v = (x - u0) * math.cos(w) + (y - v0) * math.sin(w), -(x - u0) * math.sin(w) + (y - v0) * math.cos(w)
        k = np.exp(-(v / (0.012 * np.sqrt(np.clip(1 - (2 * u / ln) ** 2, 0.02, 1)))) ** 2) * (np.abs(u) < ln / 2) * (q < 0.82)
        cv.img = L.mix(cv.img, "#1C0D07", k * 0.85)
        cv.img = L.mix(cv.img, "#B98A5C", np.exp(-((v - 0.020) / 0.009) ** 2) * (np.abs(u) < ln / 2) * (q < 0.82) * 0.55)
        cv.hgt = cv.hgt - 0.9 * k
    chip = smooth(0.42, 0.58, m + 0.5 * n) * smooth(0.48, 0.80, q) * (1 - small)
    cv.img = L.mix(cv.img, "#9A7446", chip * 0.70)
    ring = smooth(0.815, 0.835, q)
    cv.mul(1 - 0.60 * np.exp(-((q - 0.805) / 0.025) ** 2))
    cv.img = L.mix(cv.img, "#C6963E", ring)
    cv.img = L.mix(cv.img, BRASS_D, ring * np.clip(0.45 - n, 0, 0.6))
    cv.img = L.mix(cv.img, "#F2D48C", ring * np.exp(-((q - 0.90) / 0.035) ** 2) * np.clip(0.55 + 0.5 * m, 0, 1))
    cv.hgt = cv.hgt + 1.2 * ring
    cv.img = L.mix(cv.img, SAND, np.clip(-y - 0.35, 0, 1) * np.clip(0.35 + 0.8 * m, 0, 1) * 0.55 * (1 - 0.6 * ring))


def lay_spear(cv):
    """A javelin's head (V 0 = its point): dark forged iron, a filed rib down the middle, a whetted edge with nicks in it."""
    n, m = noise(cv, 0.09, 41), noise(cv, 0.018, 42)
    x = np.abs(np.modf(cv.U * 2)[0] - 0.5) * 2  # 0 on the rib of either face, 1 on the edge
    cv.mul(0.88 + 0.26 * n + 0.10 * m)
    cv.img = L.mix(cv.img, "#4A3022", np.clip(n - 0.30, 0, 0.5) * 0.7)
    cv.mul(1 - 0.55 * np.exp(-((x - 0.20) / 0.07) ** 2))
    cv.img = L.mix(cv.img, "#9BA2A3", np.exp(-(x / 0.09) ** 2) * np.clip(0.75 + 0.4 * m, 0, 1))
    e = smooth(0.80, 0.86, x)
    cv.mul(1 - 0.35 * np.exp(-((x - 0.77) / 0.05) ** 2))
    cv.img = L.mix(cv.img, "#AEB4B3", e * np.clip(0.70 + 0.40 * m, 0, 1))
    r = np.random.default_rng(8)
    k = np.zeros_like(x)
    for _ in range(6):
        v, d, w = r.uniform(0.12, 0.70), r.uniform(0.14, 0.30), r.uniform(0.008, 0.016)
        k = np.maximum(k, (smooth(1 - d, 1.0, x) > np.abs(cv.V - v) / w) * ((cv.U > 0.5) == (r.uniform() > 0.5)))
    cv.img = L.mix(cv.img, "#1E1A17", k * 0.9)
    cv.hgt = cv.hgt + 1.2 * np.exp(-(x / 0.12) ** 2) - 0.8 * k - 0.3 * e


def lay_tipwear(cv):
    """The point and the rim of a tip rubbed bright by the one under it."""
    n = noise(cv, 0.05, 23)
    cv.img = L.mix(cv.img, BRASS_L, np.exp(-cv.V / 0.22) * np.clip(0.45 + 0.7 * n, 0, 0.85))
    cv.mul(1 - 0.30 * smooth(0.80, 1.0, cv.V))


def lay_medal(kind):
    """A small struck medal: 0 a laurel wreath, 1 a palm, 2 a fighter's helmet from the side (all worn half flat)."""
    def f(cv):
        x, y, q, a = disc_of(cv)
        n, m = noise(cv, 0.08, 20 + kind), noise(cv, 0.02, 21 + kind)
        cv.img = np.broadcast_to(P.hexf(BRASS), cv.img.shape).copy()
        cv.img = L.mix(cv.img, BRASS_D, np.clip(0.45 - 0.7 * n + 0.2 * m, 0, 0.7))

        def draw(d, at):
            def leaf(cx, cy, w, ln, wd=0.075):
                c, s = math.cos(w), math.sin(w)
                d.polygon([at(cx + c * u - s * v, cy + s * u + c * v) for u, v in ((-ln, 0), (0, wd), (ln, 0), (0, -wd))], fill=255)
            if kind == 0:
                for sd in (-1, 1):
                    for i in range(7):
                        t = math.radians(-78 + i * 24)
                        for e in (-0.10, 0.10):
                            leaf(sd * (0.52 + e) * math.cos(t), (0.52 + e) * math.sin(t), (t + math.pi / 2 - 6 * e) if sd > 0 else (math.pi / 2 - t + 6 * e), 0.15)
            elif kind == 1:
                d.line([at(-0.30, -0.62), at(0.02, 0.0), at(0.20, 0.64)], fill=255, width=int(cv.w * 0.18))
                for i in range(8):
                    u = -0.35 + i * 0.13
                    for sd in (-1, 1):
                        leaf(-0.10 + 0.30 * u + sd * 0.20, u + 0.14, math.radians(72 - sd * 44), 0.22, 0.055)
            else:
                crossed(d, at, 0.88, 1.2)
        k = _mask(cv, draw)
        cv.img = L.mix(cv.img, "#3A2710", np.clip(K.blur(k, cv.ppu * 0.012) * 1.7, 0, 1) * (1 - k) * 0.75 * (q < 0.8))
        cv.img = L.mix(cv.img, BRASS_L, k * np.clip(0.75 + 0.4 * n, 0, 1))
        rim = smooth(0.80, 0.84, q)
        cv.img = L.mix(cv.img, BRASS_L, rim * np.clip(0.5 + 0.5 * m, 0, 1) * 0.8)
        cv.mul(1 - 0.5 * np.exp(-((q - 0.79) / 0.03) ** 2))
        cv.hgt = cv.hgt + 1.3 * K.blur(k, 1.0) + rim
    return f


def lay_breast(cv):
    """The breast strap: broad hide, a cord-stitched edge, victory notches cut in fives, a seam mended with coarse thread."""
    y = cv.sv / cv.H
    n = noise(cv, 0.07, 8)
    cv.img = L.mix(cv.img, WORN, np.clip(n, 0, 1) * 0.30)
    d = rect_edge(cv)
    k = 1 - smooth(0.048, 0.054, d)
    cv.img = L.mix(cv.img, WORN, k * np.clip(0.55 + 0.4 * n, 0, 0.9))
    on = np.modf(cv.su / 0.048 + 40)[0]
    g = np.exp(-((d - 0.072) / 0.008) ** 2)
    cv.mul(1 - 0.35 * g)
    cv.img = L.mix(cv.img, "#B59A66", g * ((on > 0.25) & (on < 0.8)) * 0.8)
    r = np.random.default_rng(6)
    x = -cv.W * 0.43
    i = 0
    while x < cv.W * 0.43:  # four strokes and one across them
        i += 1
        for j in range(4):
            u = cv.su - x - j * 0.030 - r.uniform(-0.004, 0.004) - 0.10 * (cv.sv - cv.H / 2)
            t = np.exp(-(u / 0.0065) ** 2) * (np.abs(cv.sv - cv.H * 0.5 - r.uniform(-0.006, 0.006)) < cv.H * 0.17)
            cv.img = L.mix(cv.img, "#120B05", t * 0.9)
            cv.img = L.mix(cv.img, "#A8814E", np.exp(-((u - 0.012) / 0.005) ** 2) * (np.abs(cv.sv - cv.H * 0.5) < cv.H * 0.17) * 0.6)
            cv.hgt = cv.hgt - 0.9 * t
        if i % 4:
            u = cv.sv - cv.H * 0.5 - 0.55 * (cv.su - x - 0.045)
            t = np.exp(-(u / 0.0065) ** 2) * (np.abs(cv.su - x - 0.045) < 0.075)
            cv.img = L.mix(cv.img, "#120B05", t * 0.9)
            cv.hgt = cv.hgt - 0.9 * t
        x += 0.20 + 0.05 * (i % 3 == 0)
    cv.hgt = cv.hgt + 0.7 * k
    del y


def lay_yoke(cv):
    """The hide the pteruges hang from: a studded border, two sewn widths, one patch in another leather."""
    n, m = noise(cv, 0.16, 4), noise(cv, 0.03, 5)
    cv.mul(0.92 + 0.18 * n)
    cv.img = L.mix(cv.img, WORN, np.clip(n - 0.2, 0, 1) * 0.40)
    d = rect_edge(cv)
    s = np.where(np.minimum(cv.sv, cv.H - cv.sv) < cv.edge, cv.su, cv.sv)
    k = 1 - smooth(0.140, 0.146, d)
    cv.img = L.mix(cv.img, HIDE_D, k * 0.75)
    cv.mul(1 - 0.45 * np.exp(-((d - 0.152) / 0.010) ** 2))
    cv.img = L.mix(cv.img, WORN, np.exp(-((d - 0.140) / 0.008) ** 2) * 0.6)
    rivets(cv, d, s, 0.095, 0.150, 0.026)
    g = np.exp(-((np.abs(cv.su) - 0.012) / 0.006) ** 2) * (d > 0.15)
    on = np.modf(cv.sv / 0.06 + 40)[0]
    z = np.exp(-(np.abs(np.abs(cv.su) + (on - 0.5) * 0.05 - 0.02) / 0.008) ** 2) * (d > 0.15) * (np.abs(cv.su) < 0.045)
    cv.mul(1 - 0.4 * g)
    cv.img = L.mix(cv.img, "#BFA06A", z * 0.8)
    cv.hgt = cv.hgt + 0.6 * k + 0.5 * z + 0.1 * m


def lay_haft(cv):
    """An ash shaft, dark from hands, a leather thong wound round its middle."""
    lay_wood(9, along=True)(cv)
    k = smooth(0.42, 0.425, cv.V) * (1 - smooth(0.60, 0.605, cv.V))
    t = np.sin(np.modf(cv.sv / 0.045 + cv.U + 50)[0] * math.pi)
    cv.img = L.mix(cv.img, HIDE_L, k)
    cv.mul(1 - k * (0.55 * (1 - t)))
    cv.hgt = cv.hgt + k * (0.5 + t)


def lay_hair(tip=RUST_D, light="#B8432C"):
    """Dyed horsehair: strands of three reds that run to the free edge (V 1), dark at the root, dusty at the ends."""
    def f(cv):
        r = np.random.default_rng(5)
        k = max(8, int(cv.W / 0.016))
        c = r.uniform(0.55, 1.25, k)
        u = cv.U * k + 0.6 * noise(cv, 0.10, 3)
        i = np.clip(u.astype(int), 0, k - 1)
        cv.mul(c[i] * (0.60 + 0.50 * cv.V))
        cv.img = L.mix(cv.img, light, (c[i] > 1.0) * smooth(0.2, 0.8, cv.V) * 0.55)
        cv.img = L.mix(cv.img, SAND, smooth(0.80, 1.0, cv.V) * 0.25)
        cv.hgt = cv.hgt + 1.2 * (c[i] - 0.9)
    return f


def lay_crest(cv):
    """The crest is a closed ring (U 0 .. 1 = left foot, up, over, right foot): the hairs stand from the foot to the ridge."""
    r = np.random.default_rng(5)
    h = 1 - np.abs(cv.U - 0.5) * 2  # 0 at the feet, 1 on the ridge
    s = cv.sv - 0.05 * h + 0.012 * noise(cv, 0.05, 6)
    k = max(8, int(cv.H / 0.014))
    c = r.uniform(0.50, 1.25, k + 2)
    i = np.clip((s / cv.H * k).astype(int), 0, k)
    c = 0.45 + 0.55 * c
    cv.mul(c[i] * (0.48 + 0.60 * h) * (0.92 + 0.2 * noise(cv, 0.07, 8)))
    cv.img = L.mix(cv.img, "#B0452C", (c[i] > 1.0) * smooth(0.3, 0.9, h) * 0.45)
    cv.img = L.mix(cv.img, "#2A0E08", (1 - smooth(0.05, 0.22, h)) * 0.7)
    cv.hgt = cv.hgt + 1.2 * (c[i] - 0.9)


def lay_chamfron(cv):
    """Dented brass: a ridge, a leather lining at its rim, an engraved border half rubbed out, one crack sewn with wire."""
    lay_brass(14, dents=9, scratches=22, dirt=0.75)(cv)
    d, x = rect_edge(cv), np.abs(cv.su)
    cv.mul(1 + 0.25 * np.exp(-(x / 0.016) ** 2) - 0.35 * np.exp(-((x - 0.040) / 0.012) ** 2))
    cv.hgt = cv.hgt + np.exp(-(x / 0.022) ** 2)
    n = noise(cv, 0.10, 6)
    e = np.exp(-((d - 0.095) / 0.008) ** 2) * np.clip(0.9 + 0.5 * n, 0, 1)
    cv.img = L.mix(cv.img, BRASS_D, e * 0.9)
    s = np.where(cv.edge < np.minimum(cv.sv, cv.H - cv.sv), cv.sv, cv.su)
    rivets(cv, d, s, 0.055, 0.125, 0.017)
    u, v = cv.su - 0.12 - 0.03 * n, cv.sv - cv.H * 0.72
    k = np.exp(-((u - 0.5 * v) / 0.006) ** 2) * (np.abs(v) < 0.10)
    cv.img = L.mix(cv.img, "#140C05", k)
    w = np.exp(-(np.abs(np.modf(v / 0.045 + 20)[0] - 0.5) * 0.045 / 0.006) ** 2) * (np.abs(u - 0.5 * v) < 0.030) * (np.abs(v) < 0.10)
    cv.img = L.mix(cv.img, "#8E969B", w)
    cv.hgt = cv.hgt + w - k


def lay_wrap(cv):
    """Straps wound round the leg, one over the other, crossed at the front; sand trodden into the lower turns."""
    n, m = noise(cv, 0.08, 4), noise(cv, 0.02, 5)
    tri = np.abs(np.modf(cv.U + 0.5)[0] - 0.5) * 2
    t = np.modf(cv.V * 5.2 + 0.55 * tri + 20)[0]
    cv.mul(0.82 + 0.22 * n)
    cv.img = L.mix(cv.img, WORN, np.exp(-((t - 0.90) / 0.05) ** 2) * np.clip(0.55 + n, 0, 1) * 0.75)
    cv.mul(1 - 0.70 * np.exp(-(np.minimum(t, 1 - t) / 0.06) ** 2))
    cv.hgt = cv.hgt + 1.2 * np.sin(np.clip(t, 0, 1) * math.pi) ** 0.5
    cv.img = L.mix(cv.img, SAND, np.clip(0.55 - cv.V * 1.2 + 0.35 * m, 0, 0.6))


def helmet(d, at):
    """A gladiator's helmet from the side, facing the horse's head: a high crest, a dome, a broad brim, a barred visor, a neck guard."""
    def fill(*q):
        d.polygon([at(*p) for p in q], fill=255)
    fill((0.80, 0.70), (0.83, 0.84), (0.74, 0.95), (0.58, 1.02), (0.38, 1.00), (0.20, 0.90), (0.06, 0.74), (0.00, 0.60), (0.10, 0.56), (0.20, 0.66))
    fill((0.80, 0.54), (0.77, 0.70), (0.64, 0.81), (0.46, 0.84), (0.30, 0.78), (0.21, 0.67), (0.18, 0.54))
    fill((1.04, 0.47), (0.94, 0.55), (0.78, 0.585), (0.20, 0.585), (0.05, 0.50), (-0.02, 0.42), (0.04, 0.40), (0.20, 0.50), (0.78, 0.505), (0.98, 0.42))
    fill((0.80, 0.49), (0.86, 0.32), (0.80, 0.10), (0.68, 0.00), (0.50, 0.03), (0.42, 0.20), (0.40, 0.49))
    fill((0.38, 0.49), (0.38, 0.22), (0.20, 0.12), (0.02, 0.10), (0.03, 0.16), (0.16, 0.26), (0.20, 0.49))


def helmet_cut(d, at):
    w = int(0.018 * at.s)
    for i in range(4):  # the bars of the visor
        x = 0.545 + i * 0.075
        d.line([at(x, 0.42), at(x + 0.012, 0.22)], fill=255, width=int(0.030 * at.s))
    d.line([at(0.48, 0.13), at(0.80, 0.13)], fill=255, width=w)
    d.line([at(0.21, 0.63), at(0.785, 0.63)], fill=255, width=w)
    d.line([at(x, y) for x, y in ((0.80, 0.71), (0.66, 0.835), (0.46, 0.87), (0.28, 0.81), (0.16, 0.69), (0.10, 0.58))], fill=255, width=w)
    for u in np.linspace(0.42, math.pi - 0.28, 11):  # the hairs of the crest
        c, s = math.cos(u), math.sin(u)
        d.line([at(0.47 + 0.36 * c, 0.60 + 0.30 * s), at(0.44 + 0.42 * c, 0.60 + 0.39 * s)], fill=255, width=w)


def lay_cantle(cv):
    """The rear bow: hide nailed on, a brass strap along its foot, a cut across it sewn up."""
    d = np.minimum(cv.sv, cv.H - cv.sv)
    n = noise(cv, 0.10, 2)
    cv.img = L.mix(cv.img, WORN, np.clip(n, 0, 1) * 0.35)
    rivets(cv, cv.H - cv.sv, cv.su, 0.085, 0.115, 0.022)
    u, v = cv.su + 0.28, cv.sv - cv.H * 0.45
    k = np.exp(-((v - 0.35 * u) / 0.007) ** 2) * (np.abs(u) < 0.16)
    w = np.exp(-((np.abs(np.modf(u / 0.050 + 20)[0] - 0.5) * 0.050) / 0.007) ** 2) * (np.abs(v - 0.35 * u) < 0.032) * (np.abs(u) < 0.17)
    cv.img = L.mix(cv.img, "#0E0804", k)
    cv.img = L.mix(cv.img, "#C7A970", w * 0.9)
    cv.hgt = cv.hgt + w - 0.8 * k
    del d


def styles():
    st = base_styles(RUST, RUST_L, motif=lambda front: lay_tooled(front, helmet, helmet_cut, box=(-0.17, 0.13, 0.10, 0.72), raised="#8A6236", ground="#1C1209"))
    plain = dict(weave=0.0, fold_amount=0.0, mottle=0.0, slub=0.0)
    for k in ("flap", "flap-1", "flap1", "knee", "leathers", "strap", "hanger"):
        st[k] = dict(st[k], col="#4A3420" if k != "strap" else HIDE_D)
    st["seat"] = dict(leather("#5E2A1C", 1, layers=[*st["seat"]["layers"][2:], lay_patch(at=((0.30, 0.55, 0.085, "#4A3420"),))], rub_col="#A0633F", rub=0.45))
    st["padded"] = dict(st["padded"], col="#5E2A1C")
    st["cantle"] = leather("#4A3420", 5, layers=[lay_cantle], rub=0.45, rub_col=WORN)
    st["pommel"] = leather("#4A3420", 6, layers=[lay_cantle], rub=0.45, rub_col=WORN)
    brass = lambda s, **kw: cloth(BRASS, [lay_brass(s, **kw)], **plain)  # noqa: E731
    st["nail"] = brass(3, dents=0, scratches=2)
    st["stirrup"] = steel(20, dents=2, wear=12, col="#54504A")
    for i in range(3):
        st["strip%d" % i] = cloth((HIDE_L, "#4B3520", "#6A4B2A")[i], [lay_strip(10 + i * 7, dust=0.45)], **plain)
    st["stripup"] = cloth("#644628", [lay_strip(40)], **plain)
    st["stripsm"] = cloth("#533A21", [lay_strip(50, dust=0.8)], **plain)
    st["tip"] = brass(6, dents=1, scratches=3)
    st["tipd"] = cloth("#987643", [lay_brass(9, dents=1, scratches=4, dirt=0.80), lay_tipwear], **plain)
    st["under"] = cloth(RUST, [lay_wool(0.75, 2)], weave=0.12, weave_period=0.034, fold_amount=0.0)
    st["rug"] = cloth("#6E2C1D", [lay_wool(0.0, 4), lay_bands, lay_patch(at=((0.80, 0.56, 0.10, "#54402A"), (0.60, 0.70, 0.07, "#8E4E32"))), lay_rughem,
                             lay_road_dust(0.16, col=SAND), ZL.lay_wear(0.12, 0.10)], weave=0.12, weave_period=0.034)
    st["yoke"] = cloth("#4A3420", [lay_yoke, lay_patch(at=((0.27, 0.40, 0.085, "#6B4A2A"),))], **plain)
    st["shield"] = cloth("#8A3522", [lay_shield], **plain)
    st["shieldback"] = cloth("#4A3420", [lay_wood(6)], **plain)
    for i in range(3):
        st["medal%d" % i] = cloth(BRASS, [lay_medal(i)], **plain)
    st["haft"] = cloth("#7E5C38", [lay_haft], **plain)
    st["head"] = cloth("#5A5F60", [lay_spear], **plain)
    st["hold"] = cloth("#76512E", [lay_strip(60)], **plain)
    st["socket"] = brass(8, dents=0, scratches=3)
    st["tuft"] = cloth(HAIR, [lay_hair()], **plain)
    st["crest"] = cloth("#8E2C1C", [lay_crest], **plain)
    st["chamfron"] = cloth(BRASS, [lay_chamfron], **plain)
    st["breast"] = cloth("#4A3420", [lay_breast], **plain)
    st["wrap"] = cloth("#5A4026", [lay_wrap], **plain)
    st["rudis"] = cloth("#A07C4C", [lay_wood(12, along=True), ZL.lay_wear(0.3, 0.3)], **plain)
    st["flask"] = cloth("#5A4028", [ZL.lay_wear(0.25, 0.2), lay_road_dust(0.12, col=SAND)], **plain)
    return st


# ---------------------------------------------------------------------------------------------------------- the set
class Gladiator(Merchant):
    CANTLE, POMMEL, BOW_SLOT = (3.92, 0.50, 8), (3.94, 0.41, 10), "hide"
    # the haunch guard's hem from above, front to tail (+X side), and its height
    HEM = np.array([(0.90, 0.66), (1.03, 0.82), (1.13, 1.03), (1.15, 1.29), (1.08, 1.57), (0.90, 1.82), (0.66, 1.96), (0.40, 1.97)])
    HEM_Y = (2.40, 2.24, 2.10, 2.02, 1.98, 1.99, 2.05, 2.14)
    count = 0

    def nm(self, s):
        self.count += 1
        return f"{s}_{self.count}"

    def cord(self, path, r, bind, part, sides=3, style="strap", slot="hide", dens=1.2):
        """A round cord along `path`; its rings are carried along without a twist (`Set.tube` pinched some of them shut)."""
        path = np.asarray(path, float)
        t = unit(np.gradient(path, axis=0))
        u = unit(np.cross(t[0], V(0.31, 0.12, 0.94) if abs(t[0][2]) < 0.8 else V(0, 1, 0)))
        rows = []
        for p, d in zip(path, t):
            u = unit(u - d * (u @ d))
            w = np.cross(d, u)
            rows.append([p + (u * math.cos(q) + w * math.sin(q)) * r for q in np.linspace(0, 2 * math.pi, sides + 1)[:-1]])
        g = self.st.grid(self.nm("cord"), np.array(rows), slot, style, bind, part, closed=True, uv="norm", share=style, dens=dens)
        g.soft, g.tube_path = True, dense(path)
        g.turned = np.ones(len(path) * sides, bool)
        return g

    def haunch(self, n=33, nr=15):
        """The surface the guard hangs on (+X side): rows from the spine down to the hem, columns front to tail. It lies on the croup and
        falls free from the widest part of the thigh; lifted afterwards till no pose of the walk, trot or gallop puts the thigh through it."""
        from scipy.interpolate import CubicSpline
        from scipy.ndimage import gaussian_filter1d, maximum_filter1d
        m = self.st.m
        bv = L.BVHTree.FromPolygons([L.Vector(q) for q in m.pos.tolist()], L.face_mask(m, self.coat).tolist())
        q, t = np.linspace(0, 1, len(self.HEM)), np.linspace(0, 1, 400)
        fine = CubicSpline(q, self.HEM)(t)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))])
        S = np.linspace(0, s[-1], n)
        H = np.stack([np.interp(S, s, fine[:, k]) for k in range(2)], 1)
        c = S / S[-1]
        hemy = np.interp(np.interp(S, s, t), q, self.HEM_Y)
        A = np.interp(c, (0, 0.12, 0.62, 1), (0.60, 0.66, 1.24, 1.42))
        ys = np.arange(3.72, 1.80, -0.03)
        E, top = np.zeros((len(ys), n)), np.zeros(n)
        D = unit(H - np.stack([0 * A, A], 1))
        for i in range(n):
            d = V(D[i, 0], 0, D[i, 1])
            top[i] = bv.ray_cast(L.Vector((0.02, 6, A[i])), L.Vector((0, -1, 0)), 6)[0][1]
            for j, y in enumerate(ys):
                hit = bv.ray_cast(L.Vector((d * 3 + V(0, y, A[i])).tolist()), L.Vector((-d).tolist()), 3.0) if y <= top[i] else (None,)
                E[j, i] = 3.0 - hit[3] if hit[0] else 0
        E = np.maximum.accumulate(E, 0)
        E = np.maximum(E, gaussian_filter1d(maximum_filter1d(E, 3, axis=1), 1.4, axis=1))
        E = np.maximum(E, gaussian_filter1d(E, 2.0, axis=0) * (E > 0))
        U = np.zeros((nr, n, 3))
        for i in range(n):
            on = E[:, i] > 0
            y, e = np.concatenate([[top[i] + 0.02], ys[on]]), np.concatenate([[0.0], np.maximum.accumulate(E[on, i] + 0.03)])
            keep = y >= hemy[i] - 0.02
            y, e = y[keep], e[keep]
            y[-1] = hemy[i]
            ln = np.concatenate([[0], np.cumsum(np.hypot(np.diff(y), np.diff(e)))])
            v = np.linspace(0, ln[-1], nr)
            yy, ee = np.interp(v, ln, y), np.interp(v, ln, e)
            U[:, i] = np.stack([D[i, 0] * ee, yy, A[i] + D[i, 1] * ee], -1)
        lift = np.zeros(U.shape[:2])
        N = L.grid_normals(U, V(1, 0.4, 0.5))
        bind, body = self.hind_bind(1), m.faces[(m.vgroup != "tail")[m.faces].all(1)].tolist()
        from scipy.ndimage import gaussian_filter
        poses = [f for _, f in self.frames]
        trees = [L.BVHTree.FromPolygons([L.Vector(k) for k in (m.pos if f is None else L.pose_points(m, f, m.pos, m.W)).tolist()], body) for f in poses]
        for r in range(7):
            Q = (U + N * lift[..., None]).reshape(-1, 3)
            W = bind(Q)
            need = np.zeros(len(Q))
            for f, tr in zip(poses, trees):
                G0 = Q if f is None else L.pose_points(m, f, Q, W)
                for i, g in enumerate(G0):
                    g = L.Vector(g.tolist())
                    at, _, _, d = tr.find_nearest(g, 0.6)
                    if at is not None:
                        need[i] = max(need[i], 0.045 - (-d if L.parity_inside(tr, g) else d))
            need = need.reshape(lift.shape)
            i = np.unravel_index(need.argmax(), need.shape)
            print("zad", r, "gdzie", i, U[i].round(2), "najglebiej", round(float(need.max()) - 0.045, 3))
            if need.max() < 0.02:
                break
            lift = lift + np.maximum(need, gaussian_filter(need, 1.2)) * 0.9
            lift = np.minimum(np.maximum(lift, gaussian_filter(lift, 1.0)), 0.30)
        # (the lift folds the last columns a little: the way out is read from the even surface under it, or the hem's two faces cross)
        Q = U + N * lift[..., None]
        k = smooth(0.45, 0.85, np.linspace(0, 1, nr))[:, None, None]
        self.U = Q * (1 - k) + gaussian_filter1d(Q, 2.2, axis=1, mode="nearest") * k + N * (0.035 + 0.17 * smooth(0.5, 0.75, c)[None, :, None]) * k  # (no cusp in the hem where it turns in under the tail)
        self.Ns = unit(gaussian_filter(L.grid_normals(self.U, V(1, 0.4, 0.5)), (2, 2, 0)) + 1.5 * gaussian_filter(N, (1, 1, 0)))
        fold = np.einsum("ijk,ijk->ij", np.cross(np.diff(self.U, axis=1)[:-1], np.diff(self.U, axis=0)[:, :-1]), self.Ns[:-1, :-1])
        print("zad zagiecia", np.argwhere(fold * np.sign(np.median(fold)) <= 0).tolist())
        print("zad lift", round(float(lift.max()), 2))
        self.S = S

    def on(self, v, c, off=0.0):
        """A point of that surface and its normal: v 0 the spine .. 1 the hem (more = below it), c 0 front .. 1 tail; the +X side."""
        R, C = self.U.shape[:2]
        x, y = np.clip(c, 0, 1) * (C - 1), np.clip(v, 0, 1) * (R - 1)
        i, j = min(int(y), R - 2), min(int(x), C - 2)
        a, b = y - i, x - j
        f = lambda A: (A[i, j] * (1 - b) + A[i, j + 1] * b) * (1 - a) + (A[i + 1, j] * (1 - b) + A[i + 1, j + 1] * b) * a  # noqa: E731
        p, n = f(self.U), unit(f(self.Ns))
        if v > 1:
            p = p + (self.U[-1, j] - self.U[-2, j]) * (v - 1) * (R - 1)
        return p + n * off, n

    def hind_bind(self, sd):
        """The top goes with the croup's skin; below, the front half with the spine and the rear half with the thigh, so the net goes to
        and fro with the leg."""
        b = self.st.m.em_bones
        side = "Right" if sd > 0 else "Left"
        hip, shin, sp, sp1 = (b.index("tripo::" + n) for n in (f"1_{side}_Limb_0", f"1_{side}_Limb_1", "Spine_0", "Spine_1"))
        own = np.sign(self.st.m.pos[:, 0]) == sd
        skin = L.surface_bind(self.st, self.croup_skin & (own | (np.abs(self.st.m.pos[:, 0]) < 0.12)), 16)

        def f(pos):
            k = smooth(3.15, 2.45, pos[:, 1])
            w = np.zeros((len(pos), len(b)))
            leg = 0.18 + 0.82 * smooth(0.35, 1.45, pos[:, 2])
            low = 0.42 * smooth(2.55, 1.95, pos[:, 1]) * smooth(1.10, 1.65, pos[:, 2])  # (the hem's rear end lies on the back of the gaskin)
            w[:, hip], w[:, shin] = leg * (1 - low), leg * low
            w[:, sp1] = (1 - leg) * smooth(0.9, 0.3, pos[:, 2])
            w[:, sp] = 1 - w.sum(1)
            return skin(pos) * (1 - k)[:, None] + w * k[:, None]
        f.keep = self.croup_skin
        return f

    def fixed(self, p, bind):
        w = bind(np.asarray(p, float)[None])
        return lambda pos: np.repeat(w, len(pos), 0)

    # ------------------------------------------------------------------------------------------------ small parts
    def disc(self, p, n, r, prof, slot, style, bind, part, m=12, size=0.30, up=V(0, 1, 0), share=None, dens=2.0, flip=1):
        """A turned disc whose picture is seen from its face: `prof` = (height, radius) in radii, rim to middle."""
        n = unit(n)
        b = unit(up - n * (up @ n))
        a = np.cross(b, n) * flip
        t = np.linspace(0, 2 * math.pi, m + 1)[:-1]
        rows = [[p + n * h * r + (a * math.cos(z) + b * math.sin(z)) * q * r for z in t] for h, q in prof]
        g = self.st.grid(self.nm("disc"), np.array(rows), slot, style, bind, part, closed=True, uv="norm", inside=p - n * 4 * r, share=share or style, dens=dens)
        g.disc = [[(q * math.cos(z), q * math.sin(z)) for z in t] for _, q in prof]
        g.W = g.H = size
        g.turned = np.ones(len(rows) * m, bool)
        return g

    def medal(self, p, n, r, kind, bind, part, m=12):
        self.disc(p, n, r, ((-0.12, 0.98), (0.16, 1.0), (0.10, 0.80), (0.20, 0.001)), "brass", "medal%d" % kind, bind, part, m=m)

    def stud(self, p, n, r, bind, part):
        n = unit(n)
        a = unit(np.cross(V(0.2, 1, 0.1), n))
        b = np.cross(n, a)
        rows = [[p + n * h * r + (a * math.cos(q) + b * math.sin(q)) * r * k for q in np.linspace(0, 2 * math.pi, 6)[:-1]] for h, k in ((-0.2, 1.0), (0.55, 0.75))]
        g = self.st.grid(self.nm("stud"), np.array(rows), "brass", "nail", bind, part, closed=True, uv="norm", share="stud", inside=p - n * 2 * r,
                         caps=(None, p + n * 0.9 * r), dens=1.4)
        g.soft, g.turned = True, np.ones(10, bool)

    def ringrow(self, name, path, x, n, half, thick, slot, style, bind, part, share=None, dens=1.3, soft=False):
        """A flat bar of diamond section along `path` (first row = V 0): `x` its width's way, `n` its face; `half`, `thick` per row."""
        rows = []
        for p, h, k in zip(path, half, thick):
            rows.append([p - x * h, p + n * k, p + x * h, p - n * k * 0.7])
        g = self.st.grid(self.nm(name), np.array(rows), slot, style, bind, part, closed=True, uv="norm", share=share or style, dens=dens)
        g.tube_path, g.soft = dense(path), soft
        g.turned = np.ones(len(path) * 4, bool)
        return g

    def strip(self, path, nrm, half, bind, style, part="Pteryges", tip=0.13):
        """One tongue of hide from its root down `path`, with a brass tip. It never turns edge-on: its width keeps one direction."""
        path = np.asarray(path, float)
        n = unit(np.mean(nrm, 0))
        d = unit(path[-1] - path[0])
        x = unit(np.cross(n, d))
        n = np.cross(d, x)
        n = n * np.sign(n @ np.mean(nrm, 0))
        h = half * np.linspace(0.90, 1.0, len(path))
        self.ringrow("strip", path[::-1], x, n, h[::-1], np.full(len(path), 0.018), "hide", style, bind, part)
        e = unit(path[-1] - path[-2])
        q = [path[-1] - e * 0.055, path[-1] + e * tip * 0.35, path[-1] + e * tip]
        self.ringrow("tip", q[::-1], x, n, half * np.array([0.10, 0.86, 1.08]), [0.012, 0.034, 0.034], "brass", "tipd" if style.startswith("strip") and part == "Pteryges" else "tip", bind, part)

    def swing(self, ax, bind, sd, more=0.16):
        """A strip goes with the guard at its root, its end `more` further with the thigh; both its edges go as one."""
        ax = np.asarray(ax, float)
        W = bind(ax)
        k = np.linspace(0, more, len(ax))[:, None]
        W = W * (1 - k)
        W[:, self.st.m.em_bones.index("tripo::1_%s_Limb_0" % ("Right" if sd > 0 else "Left"))] += k[:, 0]

        def f(pos):
            u = np.interp(-pos[:, 1], -ax[:, 1], np.arange(len(ax)))
            i = np.clip(u.astype(int), 0, len(ax) - 2)
            t = (u - i)[:, None]
            return W[i] * (1 - t) + W[i + 1] * t
        return f

    # ------------------------------------------------------------------------------------------------ the haunches
    ROWS = ((0.60, 1.10, 12, 0.122, 0.052), (0.26, 0.74, 9, 0.118, 0.095))  # of the way down: from, to; how many a side; half width; how far out

    def guard(self):
        self.haunch()
        R, C = self.U.shape[:2]
        for sd in (-1, 1):
            m, bind = V(sd, 1, 1), self.hind_bind(sd)
            cs, vs = np.linspace(0, 1, 13), np.array([1.0, 0.86, 0.70, 0.50, 0.28])
            g = np.array([[self.on(v, c, 0.004)[0] for c in cs] for v in vs]) * m
            N = np.array([[self.on(v, c)[1] for c in cs] for v in vs]) * m
            p = self.st.grid(f"under{sd}", g[:, ::sd], "felt", "under", bind, "Pteryges", inside=V(0, 2.6, 0.9), uv="norm")
            p.soft = True
            q = self.st.grid(f"underin{sd}", (g - N * 0.018)[:2, ::sd], "felt", "under", bind, "Pteryges", uv="norm", dens=0.4, share="underin",
                             inside=V(4 * sd, 2.6, 0.9))
            q.turned, q.tube_path = np.ones(2 * 13, bool), dense((g + N * 0.05)[0])
            for row, (v0, v1, k, half, off) in enumerate(self.ROWS):
                r = np.random.default_rng(31 + row)
                for j in range(k):
                    c = np.clip((j + 0.5) / k, 0.03, 0.97)
                    ln = v1 + r.uniform(-0.025, 0.025)
                    pn = [self.on(v, c, (off + 0.016 * (j % 2)) * (0.45 + 0.55 * min(1, u / 0.35)) + 0.012 * u) for u, v in zip((0, 0.35, 0.7, 1), np.linspace(v0, ln, 4))]
                    ax, nn = np.array([a for a, _ in pn]) * m, np.array([b for _, b in pn]) * m
                    b = self.swing(ax, bind, sd, 0.10 + 0.08 * (row == 0))
                    self.strip(ax, nn, half * r.uniform(0.90, 1.04), b, "stripup" if row else "strip%d" % ((j * 2 + j // 3) % 3), tip=0.125)
        # the hide they hang from
        vs, ts = np.linspace(0.02, 0.70, 9), np.linspace(-1, 1, 11)
        half = 0.52 - 0.04 * vs
        P0, N = self.cr(vs[:, None], ts[None] * half[:, None], 0.055 + 0.075 * np.abs(ts)[None] ** 2)
        # (over the roots of every tongue: the guard stands off the croup by more at the flanks)
        q = self.U.shape
        tri = [(i * q[1] + j, i * q[1] + j + 1, (i + 1) * q[1] + j + 1, (i + 1) * q[1] + j) for i in range(q[0] - 1) for j in range(q[1] - 1)]
        side = [L.BVHTree.FromPolygons([L.Vector(k) for k in (self.U * [sd, 1, 1]).reshape(-1, 3).tolist()], tri) for sd in (-1, 1)]
        up = np.zeros(P0.shape[:2])
        for i in np.ndindex(up.shape):
            hit = [s.ray_cast(L.Vector((P0[i] + N[i] * 0.6).tolist()), L.Vector((-N[i]).tolist()), 0.8)[0] for s in side]
            up[i] = max([0.0] + [float((np.array(k) - P0[i]) @ N[i]) + 0.095 for k in hit if k])
        from scipy.ndimage import gaussian_filter, maximum_filter
        P0 = P0 + N * np.maximum(up, gaussian_filter(maximum_filter(up, 3), 0.8))[..., None] * (0.25 + 0.75 * smooth(0.25, 0.75, np.abs(ts)))[None, :, None]
        self.yoke = P0, N
        self.st.plate("yoke", P0, "hide", "yoke", self.b_croup, "Pteryges", N, thick=0.05, sides="tlr", uv="norm", dens=1.2)

    # ------------------------------------------------------------------------------------------------ shield and javelins
    SHIELD = (0.0, 3.25, 2.21), 44, 0.60, 22  # its middle, how far its face looks up (degrees), radius, the javelins' slant

    def trophy(self):
        st, tail = self.st, self.st.m.vgroup == "tail"
        c, e, r, slant = self.SHIELD
        c = V(*c)
        b = L.point_bind(st, c - V(0, 0.1, 0.1), tail, 40)
        if VARIANT == "v1b":  # as in the brief: it stands up behind the cantle
            c, e, slant = V(0, 4.45, 0.98), 12, 52
            b = self.rigid(V(0, 3.6, 0.9), self.croup_skin)
        e = math.radians(e)
        n, v, x = V(0, math.sin(e), math.cos(e)), V(0, math.cos(e), -math.sin(e)), V(1, 0, 0)
        self.disc(c, n, r, ((-0.10, 0.985), (0.015, 1.0), (0.055, 0.93), (0.035, 0.835), (0.105, 0.45), (0.13, 0.001)), "shield", "shield", b, "Tarcza", m=24, size=1.10,
                  dens=1.0)
        self.disc(c, -n, r, ((0.10, 0.985), (0.0, 0.80), (-0.06, 0.02)), "shield", "shieldback", b, "Tarcza", m=20, size=0.5, dens=0.5)
        for i in range(12):
            t = 2 * math.pi * (i + 0.5) / 12
            self.stud(c + n * r * 0.055 + (x * math.cos(t) + v * math.sin(t)) * r * 0.915, n, 0.036, b, "Tarcza")
        for sd in (-1, 1):
            a = math.radians(slant)
            d = x * sd * math.cos(a) + v * math.sin(a)
            o = c - n * (0.095 + 0.045 * (sd > 0))
            w = np.cross(n, d)
            at = lambda t, d=d, o=o: o + d * t  # noqa: E731
            self.cord([at(t) for t in np.linspace(-1.42, 1.32, 6)], 0.055, b, "Oszczepy", sides=5, style="haft", slot="felt", dens=1.0)
            self.ringrow("head", [at(t) for t in (1.34, 1.42, 1.50, 1.60, 1.86)], w, n, [0.050, 0.050, 0.150, 0.135, 0.008], [0.045, 0.040, 0.044, 0.040, 0.008], "tread", "head", b,
                         "Oszczepy", dens=1.6)
            self.ringrow("socket", [at(t) for t in (1.20, 1.30, 1.44)], w, n, [0.080, 0.070, 0.058], [0.080, 0.070, 0.058], "brass", "socket", b, "Oszczepy")
            self.ringrow("butt", [at(t) for t in (-1.38, -1.45, -1.62)], w, n, [0.066, 0.060, 0.006], [0.066, 0.060, 0.006], "brass", "socket", b, "Oszczepy")
            u = [[at(t) + (w * math.cos(q) + n * math.sin(q)) * rr for q in np.linspace(0, 2 * math.pi, 8)[:-1]] for t, rr in ((1.24, 0.050), (1.13, 0.125), (0.96, 0.150), (0.76, 0.095))]
            g = st.grid(self.nm("tuft"), np.array(u), "hair", "tuft", b, "Oszczepy", closed=True, uv="norm", share="tuft", caps=(None, at(0.64)), dens=1.4)
            g.tube_path = dense([at(t) for t in (0.66, 1.24)])
            g.turned = np.ones(28, bool)
            if VARIANT == "v1b":
                continue
            # the crupper: a strap a side from the yoke along the dock to the shield's back
            p = self.cr(0.62, 0.22 * sd, 0.050)[0]
            path = np.array([p, V(0.255 * sd, 3.255, 1.66), V(0.255 * sd, 3.225, 1.90), V(0.255 * sd, *(c - n * 0.05 + v * 0.05)[1:])])

            def bs(pos):
                k = smooth(1.45, 2.0, pos[:, 2])[:, None]
                return self.b_croup(pos) * (1 - k) + b(pos) * k
            y = unit(np.gradient(path, axis=0))
            rows = [[p - x * 0.05, p + np.cross(q, x) * 0.018, p + x * 0.05, p - np.cross(q, x) * 0.012] for p, q in zip(path, y)]
            g = st.grid(self.nm("crup"), np.array(rows), "hide", "strap", bs, "Tarcza", closed=True, uv="norm", share="crup", dens=1.2)
            g.tube_path, g.turned = dense(path), np.ones(16, bool)
            # what holds it: a broad pale strap from the nailed border of the croup's hide, over the rim, nailed on its face
            P0, N = self.yoke
            t = math.radians(28) * sd
            o = x * math.sin(t) + v * math.cos(t)
            i = np.argsort(P0[-1, :, 0])
            (a0, n0), (a1, n1) = (([np.interp(q, P0[k, i, 0], P0[k, i, j]) for j in range(3)], unit([np.interp(q, P0[k, i, 0], N[k, i, j]) for j in range(3)])) for k, q in ((-3, 0.27 * sd), (-1, 0.28 * sd)))
            a0, a1 = V(*a0) + n0 * 0.018, V(*a1) + n1 * 0.045
            path = np.array([a0, a1, c + o * r * 1.07 - n * 0.045, c + o * r * 1.07 + n * 0.040, c + o * r * 0.90 + n * 0.066, c + o * r * 0.74 + n * 0.062])
            d = [unit(a1 - a0), unit(path[2] - path[0]), unit(n - o * 0.6), unit(n - o * 0.8), -o, -o]
            wide = [x, x, *[unit(np.cross(o, n)) * np.sign(np.cross(o, n)[0]) + x * 0.6] * 4]
            up = [n0, n1, o, o, n, n]

            def hs(pos):
                k = smooth(a1[2] - 0.02, path[2][2] - 0.03, pos[:, 2])[:, None]
                return self.b_croup(pos) * (1 - k) + b(pos) * k
            rows = []
            for i, p in enumerate(path):
                y, h = unit(wide[i]), 0.068 if i < 5 else 0.050
                z = np.cross(d[i], y)
                z = unit(z * np.sign(z @ up[i]))
                rows.append([p - y * h, p + z * 0.018, p + y * h, p - z * 0.014])
            g = st.grid(self.nm("hold"), np.array(rows), "hide", "hold", hs, "Tarcza", closed=True, uv="norm", share="hold", dens=1.8, caps=(None, path[-1] - o * 0.02))
            g.tube_path, g.turned = dense(path), np.ones(24, bool)
            self.stud(path[0] + n0 * 0.02 + d[0] * 0.05, n0, 0.045, self.b_croup, "Tarcza")
            self.stud(path[4] + n * 0.02, n, 0.045, b, "Tarcza")
            y = unit(path[2] - path[1])  # its buckle, halfway
            q, z = path[1] + (path[2] - path[1]) * 0.45, unit(n1 + o)
            self.ringrow("buckle", [q - y * 0.045, q + y * 0.045], x, unit(z - y * (z @ y)), [0.095, 0.095], [0.035, 0.035], "brass", "nail", hs, "Tarcza")
        if VARIANT != "v1b":  # the padded roll it rests on
            self.cord([c - n * 0.21 + x * k for k in (-0.34, 0, 0.34)], 0.085, b, "Tarcza", sides=6, style="strap")

    # ------------------------------------------------------------------------------------------------ the flank cloth
    def skirt(self):
        super().skirt()
        for p in self.st.pieces:  # what lies hidden under the flap stays under it
            if p.name in ("rug1", "rug-1"):
                for row in p.rows[-5:]:
                    for q in row:
                        q.x -= math.copysign(0.035, q.x)

    def bag(self, sd, bind):
        """On the cloth over the old stirrup: a big medal, three short tongues under it."""
        p = V(float(self.out(-1.215)) + 0.03, 2.50, -1.215) * [sd, 1, 1]
        keep, n = self.fixed(p, bind), V(sd, 0, 0)
        for dz, ln in ((-0.115, 0.27), (0.115, 0.27), (0.0, 0.36)):
            q = p + V(0.006 * sd, -0.10, dz)
            self.strip([q, q + V(0.01 * sd, -ln / 2, dz * 0.12), q + V(0.012 * sd, -ln, dz * 0.25)], [n] * 3, 0.056, keep, "stripsm", "Ozdoby", tip=0.10)
        self.medal(p + n * 0.02, n, 0.175, 0, keep, "Ozdoby", m=16)

    def tassels(self, name, path, nrm, bind, part, step, ln=0.17, seed=0, out=None):
        """The hem of the flank cloth: short tongues with brass tips, as on the haunches."""
        path, nrm = np.asarray(path), np.asarray(nrm)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        k = max(2, int(round(s[-1] / 0.235)))
        w = s[-1] / k
        at = lambda x, A: np.array([np.interp(x, s, A[:, j]) for j in range(3)])  # noqa: E731
        for i in range(k):
            x = (i + 0.5) * w
            n, p = unit(at(x, nrm) * [1, 0.2, 1]), at(x, path)
            b = self.fixed(p, bind)
            p = p + n * (0.012 + 0.010 * (i % 2)) + V(0, 0.05, 0)
            d = V(0, -1, 0) + n * 0.03
            t = unit(np.cross(n, d))
            for j, (rows, slot, style, dn) in enumerate((([(0.0, 0.100), (0.20, 0.105)], "hide", "stripsm", 1.4), ([(0.17, 0.112), (0.235, 0.100), (0.315, 0.012)], "brass", "tip", 1.4))):
                g = self.st.grid(f"{name}{i}{j}", np.array([[p + d * y - t * h, p + d * y + n * (0.008 + 0.012 * j), p + d * y + t * h] for y, h in rows[::-1]]), slot, style, b, part,
                                 uv="norm", inside=p - n * 3, share=f"hem{j}", dens=dn)
                g.turned = np.ones(len(rows) * 3, bool)

    # ------------------------------------------------------------------------------------------------ the front
    def front(self):
        st = self.st
        a = np.linspace(-60, 60, 16)
        line = lambda q: 2.98 + 0.80 * (np.abs(q) / 80) ** 1.5  # noqa: E731
        rows, nn = zip(*[self.ch(line(a) + d, a, o) for d, o in ((-0.120, 0.055), (0, 0.085), (0.120, 0.055))])
        for q in (-30, -20, -10, 0, 10, 20, 30):
            p, n = self.ch(line(q) - 0.08, q, 0.055)
            ln = 0.42 - 0.0045 * abs(q)
            x = unit(np.cross(n, V(0, -1, 0)))
            pts = [p, p + V(0, -ln / 2, 0) + n * 0.03, p + V(0, -ln, 0) + n * 0.035 - x * 0]
            self.strip(pts, [n] * 3, 0.088, self.rigid(p, self.chest_skin), "stripsm", "Ozdoby", tip=0.12)
        st.plate("collar", np.array(rows), "hide", "breast", self.b_chest, "Napiersnik", np.array(nn), thick=0.05, dens=1.6)
        for q, r, k in ((-47, 0.085, 1), (-27, 0.110, 2), (0, 0.165, 0), (27, 0.110, 1), (47, 0.085, 2)):
            p, n = self.ch(line(q) - (0.03 if q == 0 else 0), q, 0.095)
            self.medal(p, n, r, k, self.rigid(p, self.chest_skin), "Napiersnik", m=16 if q == 0 else 12)

    def chamfron(self):
        """Dented brass from the nose to the poll, a flange over each eye, a horsehair crest on top."""
        st, b = self.st, self.b_head
        ss_ = np.array([0.08, 0.18, 0.32, 0.46, 0.60, 0.72, 0.84, 0.95])
        hw = np.array([0.20, 0.32, 0.38, 0.37, 0.35, 0.40, 0.50, 0.44])
        ts = np.linspace(-1, 1, 9)
        P0, N = self.fc(ss_[:, None] + 0.05 * np.abs(ts)[None] ** 1.5 * (ss_ < 0.1)[:, None], hw[:, None] * ts[None], 0.05)
        P0 = P0 + N * (0.032 * np.exp(-(ts / 0.25) ** 2))[None, :, None]
        r = np.random.default_rng(4)
        P0[1:-1, 1:-1] -= N[1:-1, 1:-1] * (r.uniform(0, 1, (6, 7)) ** 4 * 0.030)[..., None]  # dents
        # (kon_baza counts the ends of the forelock as an ear: the real ears stand behind z -2.64)
        head = L.BVHTree.FromPolygons([L.Vector(q) for q in st.m.pos.tolist()], L.face_mask(st.m, ~(self.ear & (st.m.pos[:, 2] > -2.64)) & ~self.rein).tolist())
        from scipy.ndimage import gaussian_filter, gaussian_filter1d, maximum_filter

        def over(P0, N, q=np.linspace(0, 1, 6)):
            """How much a plate has to rise at each point for the forelock to lie under it, strands between the points as well."""
            up = np.zeros(P0.shape[:2])
            for i, j in np.ndindex(up.shape[0] - 1, up.shape[1] - 1):
                for a, c in ((a, c) for a in q for c in q):
                    f = lambda A: (A[i, j] * (1 - c) + A[i, j + 1] * c) * (1 - a) + (A[i + 1, j] * (1 - c) + A[i + 1, j + 1] * c) * a  # noqa: E731
                    p, w = f(P0), unit(f(N))
                    hit = head.ray_cast(L.Vector((p + w * 0.5).tolist()), L.Vector((-w).tolist()), 0.5)[0]
                    if hit:
                        up[i:i + 2, j:j + 2] = np.maximum(up[i:i + 2, j:j + 2], min(0.20, float((np.array(hit) - p) @ w) + 0.03))
            return up
        up = over(P0, N)
        print("grzywka pod naczolkiem", up.round(2).tolist())
        P0 = P0 + N * np.maximum(up, gaussian_filter(maximum_filter(up, 3), 0.8))[..., None]
        st.plate("chamfron", P0, "brass", "chamfron", b, "Naczolek", N, thick=0.045, roll=0.012, dens=1.5)
        for sd in (-1, 1):
            q = np.linspace(0, 1, 6)
            s = 0.42 + 0.40 * q
            t0 = np.interp(s, ss_, hw) * sd * 0.93
            rows, nn = [], []
            for a, off in ((0.0, 0.055), (1.0, 0.125)):
                p, n = self.fc(s, t0 + sd * a * 0.15 * np.sin(np.pi * q) ** 0.6, off * (0.55 + 0.45 * np.sin(np.pi * q)))
                rows.append(p)
                nn.append(n)
            rows, nn = np.array(rows), np.array(nn)
            rows = rows + nn * gaussian_filter1d(maximum_filter(over(rows, nn).max(0), 3), 0.8)[None, :, None]  # (both edges alike: no folds)
            st.plate(f"brow{sd}", np.array(rows)[::-1][:, ::sd], "brass", "tip", b, "Naczolek", np.array(nn)[::-1][:, ::sd], thick=0.03, sides="blr", dens=0.8)
        n = self.fc(0.70, 0.0)[1]
        p = P0[5, 4] + n * 0.035
        self.medal(p, n, 0.115, 2, b, "Naczolek")
        for sd in (-1, 1):  # two more on the bridle's temples
            p, n = self.fc(0.88, 0.80 * sd, 0.055)
            self.medal(p, n, 0.085, 1, b, "Naczolek")
        # the crest: from the forehead over the poll, its ridge cut in one round line, the ends of the hair uneven
        k = np.linspace(0, 1, 11)
        base = np.array([self.fc(s, 0.0, 0.06)[0] for s in 0.76 + 0.30 * k])
        base[:, 0] = 0
        end = base[-1]
        base = np.vstack([base[k <= 0.75], *[end + V(0, 0.10 - 0.07 * j, 0.10 * j) for j in range(0, 4)]])
        base = np.vstack([base[:1], gaussian_filter1d(base, 1.2, axis=0, mode="nearest")[1:-1], base[-1:]])
        k = np.linspace(0, 1, len(base))
        up = unit(np.stack([0 * k, 1.05 - 0.75 * k, -0.62 + 1.55 * k], -1))
        ht = 0.42 * np.clip(np.sin(math.pi * (0.20 + 0.70 * k)), 0, 1) ** 0.7
        w = 0.075 * np.sin(math.pi * np.clip(0.12 + 0.80 * k, 0, 1)) ** 0.5
        x = V(1, 0, 0)
        rows = [[p - x * 0.045, p + u * h * 0.55 - x * q, p + u * h * 0.93 - x * q * 0.8, p + u * h, p + u * h * 0.93 + x * q * 0.8, p + u * h * 0.55 + x * q, p + x * 0.045]
                for p, u, h, q in zip(base, up, ht, w)]
        g = st.grid("crest", np.array(rows), "hair", "crest", b, "Kita", closed=True, uv="norm", dens=1.3, caps=(base[0] + up[0] * ht[0] * 0.5, base[-1] + up[-1] * ht[-1] * 0.5))
        g.tube_path = dense(base + up * (ht * 0.5)[:, None])
        g.turned = np.ones(len(base) * 7, bool)
        self.ringrow("comb", base[:-2], x, V(0, 1, 0), np.full(len(base) - 2, 0.070), np.full(len(base) - 2, 0.05), "brass", "tip", b, "Kita", dens=1.0)

    # ------------------------------------------------------------------------------------------------ legs and small things
    def wraps(self):
        m = self.st.m
        leg = (m.vgroup != "tail") & (m.pos[:, 1] < 1.6)
        for sx in (-1, 1):
            for fore in (True, False):
                own = leg & (np.sign(m.pos[:, 0]) == sx) & ((m.pos[:, 2] < 0) == fore)
                b = L.surface_bind(self.st, own, 8)
                ys = np.linspace(0.62, 1.24, 6) if fore else np.linspace(0.66, 1.22, 6)
                rows, mid = [], []
                for i, y in enumerate(ys):
                    q = m.pos[own & (np.abs(m.pos[:, 1] - y) < 0.09)]
                    lo, hi = q.min(0), q.max(0)
                    c, r = (lo + hi) / 2, (hi - lo) / 2 + 0.034 + 0.010 * (i % 2)
                    mid.append(V(c[0], y, c[2]))
                    rows.append([V(c[0] + math.sin(t) * r[0], y + 0.03 * math.cos(t), c[2] - math.cos(t) * r[2]) for t in np.linspace(0, 2 * math.pi, 9)[:-1]])
                g = self.st.grid(self.nm("wrap"), np.array(rows), "hide", "wrap", b, "Owijki", closed=True, uv="norm", share="wrapf" if fore else "wrapr", dens=1.7)
                g.tube_path, g.turned = dense(mid), np.ones(48, bool)
                # its end: a knot outside, two loose thongs
                p = V(mid[4][0] + sx * (abs(rows[4][2 if sx > 0 else 6][0] - mid[4][0]) + 0.01), mid[4][1], mid[4][2])
                self.stud(p, V(sx, 0, 0), 0.045, self.fixed(p, b), "Owijki")

    def rudis(self):
        """The wooden sword given to a freed gladiator, hung on the left behind the saddle; on the right his oil flask."""
        pn = [self.cr(0.075, -t, 0.175) for t in (0.34, 0.42, 0.60, 0.80, 0.97)]
        n = unit(np.mean([q[1] for q in pn], 0))
        p = np.array([q[0] for q in pn])
        c, d = p[0], unit(p[-1] - p[0])
        n = unit(n - d * (n @ d))
        x = np.cross(n, d)
        b = self.rigid(c + d * 0.2, self.croup_skin)
        at = lambda t: c + n * 0.03 + d * t  # noqa: E731
        self.ringrow("rudis", [at(t) for t in (1.02, 0.90, 0.55, 0.24)], x, n, [0.006, 0.066, 0.058, 0.070], [0.006, 0.022, 0.028, 0.028], "felt", "rudis", b, "Sprzet", dens=1.4)
        self.ringrow("rguard", [at(0.19), at(0.25)], x, n, [0.125, 0.125], [0.05, 0.05], "felt", "rudis", b, "Sprzet", dens=1.2)
        self.ringrow("rgrip", [at(0.0), at(0.20)], x, n, [0.040, 0.040], [0.040, 0.040], "hide", "strap", b, "Sprzet")
        self.stud(at(-0.01), -d, 0.058, b, "Sprzet")
        for t in (0.34, 0.66):
            self.ringrow("rloop", [at(t) - x * 0.12, at(t) - x * 0.05 + n * 0.045, at(t) + x * 0.05 + n * 0.045, at(t) + x * 0.12], d, n, np.full(4, 0.040), np.full(4, 0.012), "hide", "strap", b, "Sprzet")
        p, n = self.cr(0.115, 0.64, 0.115)
        up = unit(V(0, 1, 0) - n * n[1])
        b = self.rigid(p, self.croup_skin)
        self.lathe("flask", p, ((-0.17, 0.07), (-0.10, 0.145), (0.02, 0.150), (0.10, 0.085), (0.15, 0.045), (0.20, 0.070)), "hide", "flask", b, "Sprzet", 9, axis=up,
                   caps=(-0.19, 0.19), dens=1.2)
        self.ringrow("flstrap", [p + up * 0.13 + n * 0.05, p + up * 0.28 + n * 0.0, p + up * 0.46 - n * 0.02], np.cross(up, n), n, [0.030] * 3, [0.014] * 3, "hide", "strap", b, "Sprzet")

    def signature(self):
        import lux_board as B
        self.frames = B.poses(self, tempfile.mkdtemp())
        self.guard()
        self.trophy()
        self.front()
        self.chamfron()
        self.wraps()
        self.rudis()

    def build(self):
        self.signature()
        self.saddle()
        return self.st


def gladiator_coat(body):
    """The horse as the game shows it under this skin: its texture times coatTint (Logic/Mounts)."""
    k = [min(1.0, a / b) for a, b in zip(COAT, HORSE)]
    im = next(n.image for n in body.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE")
    a = np.array(im.pixels[:], np.float32).reshape(-1, 4)
    a[:, :3] *= np.array(k, np.float32)
    im.pixels[:] = a.ravel()
    im.update()
    im.pack()
    return body


CLOSE = [("tarcza i skrzyzowane oszczepy", 180, 34, (0, 3.2, 1.9), 3.9),
         ("tarcza z bliska", 168, 40, (0, 3.25, 2.3), 1.7),
         ("pteryges na zadzie", 122, 14, (0.9, 2.7, 1.2), 2.4),
         ("skora krzyzowa: guzy i lata", 180, 62, (0, 3.6, 0.9), 2.4),
         ("helm na tybince", 86, 8, (0.8, 3.15, -0.45), 2.2),
         ("drewniany miecz wyzwolenca", 258, 14, (-0.8, 3.1, 0.5), 2.0),
         ("naczolek i kita", 34, 10, (0, 5.05, -2.6), 2.1),
         ("napiersnik: karby i medale", 12, 6, (0, 2.95, -2.0), 2.4),
         ("strzemie, derka, medal", 66, 12, (0.9, 2.65, -1.1), 2.6),
         ("owijki", 60, 10, (0.2, 0.95, -0.4), 3.6)]
CFG = dict(riders=("zelazny_lord", "straznik_lasu", "wladca_nocy"), hangs=("Pteryges", "Tarcza", "Oszczepy", "Sprzet"), close=CLOSE)

if __name__ == "__main__":
    import lux_board as B
    B.NOT_WORN = (*B.NOT_WORN, "Tarcza", "Oszczepy", "Kita", "Ozdoby", "Sprzet")
    _body, _aim = B.W.body, B.W.aim
    B.W.body = lambda m, out: gladiator_coat(_body(m, out))

    def aim(cam, target, yaw, pitch, **kw):
        """The wardrobe icon (512 px) shows this set from behind: its signature is there."""
        if B.bpy.context.scene.render.resolution_x == 512:
            target, yaw, pitch, kw = (0, 2.95, -0.10), 140, 24, dict(ortho=6.6)
        return _aim(cam, target, yaw, pitch, **kw)
    B.W.aim = aim
    if "--variant" in sys.argv:
        VARIANT = sys.argv[sys.argv.index("--variant") + 1]
    if os.environ.get("MG_DRAFT"):  # a look at the shapes without the fit
        L.settle = lambda *a, **k: None
    run(Gladiator, styles, "gear_mountskin_gladiator", "Rząd Gladiatora", "art/mounts/gear/gear_mountskin_gladiator.glb", "v3", **CFG)
