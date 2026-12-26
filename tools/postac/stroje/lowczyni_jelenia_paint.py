"""Painter layers of the outfit "Lowczyni Jelenia" (postac.lowczyni_jelenia): the fawn's coat (spots, spine, rump patch), the woven
rowan-red tape, bark, antler, tooled leather, the berries and leaves. The canvas and the noise are uczen_akademii's."""

import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402,F401,I001
import numpy as np  # noqa: E402

import wilcza_skora as WL  # noqa: E402  the strands of fur
from uczen_akademii import P, interp, lerp, ss  # noqa: E402
from wladca_nocy_kit import mix, noise  # noqa: E402

FAWN, FAWN_D, FAWN_L = "#A67A4E", "#6B4326", "#CDA06C"
CREAM, CREAM_D = "#EADFC4", "#B7A47F"
BARK, BARK_D, BARK_L = "#5A4231", "#2B1F18", "#8D6D50"
ROWAN, ROWAN_D, ROWAN_L = "#B3301E", "#6B1A14", "#D8603A"
BONE, BONE_D = "#E3D6B6", "#8E7450"
LINEN, LINEN_D = "#D2C6A8", "#9C8E70"
JERKIN, JERKIN_D, JERKIN_L = "#5E3F2A", "#33211A", "#9A6E48"
WOOL, WOOL_D, WOOL_L = "#54432F", "#2F2519", "#8A7350"
SUEDE, SUEDE_L = "#81583A", "#B48A5E"
TROUSER = "#8A7C64"
LEAF, LEAF_L = "#6C6A34", "#A39A52"

COAT = {"ky": 1.0, "len": 1.7}  # the mantle's middle: true studs along the spine per canvas stud, its length; set by the geometry


def coat_spots(seed=4):
    """The fawn's spots in studs of the hide (u across from the spine, t up from the hem): two rows along the spine, then
    scattered ones that thin out to the edges; none on the rump patch."""
    r, out = random.Random(seed), []

    def free(u, t, k):
        return all(math.hypot(u - a, t - b) > k for a, b, *_ in out) and math.hypot(u / 0.52, (t - RUMP[0]) / 0.44) > 1.0
    for s in (-1, 1):
        for k in range(9):
            u, t = s * (0.155 + 0.02 * math.sin(k * 1.9)), 0.62 + 0.165 * k + r.uniform(-0.02, 0.02)
            if free(u, t, 0.10):
                out.append((u, t, r.uniform(0.046, 0.056), r.uniform(0.060, 0.076)))
    for _ in range(2600):
        u, t = r.uniform(-2.2, 2.2), r.uniform(0.20, 1.75)
        if abs(u) < 0.27 or not free(u, t, 0.215 + 0.03 * abs(u)):
            continue
        k = r.uniform(0.80, 1.12)
        out.append((u, t, 0.054 * k, 0.066 * k))
    return out


RUMP = (0.40, 0.330, 0.270)  # the pale patch: its middle over the hem, half width, half height (studs)


def coat_zone(cv):
    """The colours of the hide under the strands."""
    def f(U_, V_):
        rng = np.random.default_rng(8)
        h, w = U_.shape
        n = P.value_noise(h, w, max(6, w * 0.05), rng) * 0.6 + P.value_noise(h, w, max(4, w * 0.018), rng) * 0.4
        x, t = cv.su, cv.sv * COAT["ky"]
        fawn, dark, light, cream = (P.hexf(c) for c in (FAWN, FAWN_D, FAWN_L, CREAM))
        col = np.broadcast_to(fawn, (h, w, 3)).copy()
        ax = np.abs(x)
        col = WL.mixc(col, dark * 1.10, np.clip((0.30 - ax + 0.06 * n) / 0.26, 0, 1) * 0.55)
        col = WL.mixc(col, dark * 0.62, np.clip((0.062 - ax + 0.02 * n) / 0.030, 0, 1) * 0.90)
        col = WL.mixc(col, light, np.clip((ax - 0.75 + 0.12 * n) / 0.55, 0, 1) * 0.60)
        # the flanks redder and darker in broad patches, no flat colour anywhere
        col = WL.mixc(col, P.hexf("#8A5834"), np.clip(n - 0.05, 0, 1) * 0.45)
        col = WL.mixc(col, dark, np.clip((t - COAT["len"] + 0.42 + 0.08 * n) / 0.30, 0, 1) * 0.45)
        # the rump: a pale heart with a dark brown rim
        cz, a, b = RUMP
        ty = (t - cz) / b
        r_ = np.sqrt((x / (a * (0.86 + 0.20 * np.clip(ty, -1, 1)))) ** 2 + (ty + 0.22 * np.exp(-(x / 0.10) ** 2) * (ty > 0)) ** 2) + 0.05 * n
        col = WL.mixc(col, dark * 0.50, np.clip((1.30 - r_) / 0.10, 0, 1) * 0.92)
        col = WL.mixc(col, np.minimum(cream * 1.0, 0.95), np.clip((1.04 - r_) / 0.08, 0, 1))
        m = np.zeros((h, w), np.float32)
        for u, tt, ru, rt in coat_spots():
            q = np.sqrt(((x - u) / ru) ** 2 + ((t - tt) / rt) ** 2) + 0.06 * n
            m = np.maximum(m, np.clip((1.12 - q) / 0.22, 0, 1))
        return WL.mixc(col, np.minimum(cream * 1.03, 0.96), m * 0.96)
    return f


def lay_coat(seed=3):
    def f(cv):
        WL.fur_paint(cv, coat_zone(cv), lambda u, v: ((u - 0.5) * 1.0, 1.0), (0.045, 0.085), 4.6, root=0.74, tip=1.10, seed=seed, relief=0.55)
    return f


def lay_locks(col, dark, seed=5, size=(0.07, 0.14), root=0.66):
    """Longer winter hair: the collar, the boot cuffs, the tail's sides."""
    def f(cv):
        def zone(U_, V_):
            n = P.value_noise(*U_.shape, max(5, int(cv.ppu * 0.12)), np.random.default_rng(seed))
            return WL.mixc(np.broadcast_to(P.hexf(col), U_.shape + (3,)).copy(), P.hexf(dark), np.clip(0.25 + 0.7 * n, 0, 1) * 0.7)
        WL.fur_paint(cv, zone, lambda u, v: (0.15, 1.0), size, 4.6, root=root, tip=1.12, seed=seed)
    return f


def lay_tail():
    """The deer's tail: as pale as the patch it lies on, fawn at the root (a brown one cut the pale heart into a ring); V 1 at the root."""
    def f(cv):
        def zone(U_, V_):
            n = P.value_noise(*U_.shape, max(4, int(cv.ppu * 0.06)), np.random.default_rng(3))
            a = np.abs(U_ - 0.5) * 2 + 0.12 * n
            col = np.broadcast_to(np.minimum(P.hexf(CREAM), 0.95), U_.shape + (3,)).copy()
            col = WL.mixc(col, P.hexf(FAWN_L), np.clip((0.75 - a) / 0.5, 0, 1) * np.clip((V_ - 0.35) / 0.5, 0, 1) * 0.8)
            return WL.mixc(col, P.hexf(FAWN_D), np.clip((a - 0.84) / 0.10, 0, 1) * 0.55)  # a shaded edge: it lies on the pale patch
        WL.fur_paint(cv, zone, lambda u, v: ((u - 0.5) * 0.6, 1.0), (0.06, 0.11), 5.0, root=0.70, tip=1.10, seed=7)
    return f


# ---------------------------------------------------------------------------------------------------------------
# cloth


def tape(cv, d, s, w, step=None, ground=ROWAN, fig=CREAM, dark=ROWAN_D):
    """The woven tape at depth d (0..w across it), running along s: rowan red, cream lozenges, dark selvedges."""
    step = step or w * 1.35
    m = ((d > 0) & (d < w)).astype(np.float32)
    y = (d / w - 0.5) * 2
    p = np.abs(2 * ((s / step) % 1.0) - 1)
    loz = p + np.abs(y) / 0.74
    row = 0.90 + 0.10 * np.sin(s * 2 * math.pi / 0.020) * np.sin(d * 2 * math.pi / 0.024)
    c = np.broadcast_to(P.hexf(ground), cv.img.shape).copy()
    c = WL.mixc(c, P.hexf(fig), np.clip((0.64 - loz) / 0.07, 0, 1))
    c = WL.mixc(c, P.hexf(dark), np.clip((0.30 - loz) / 0.07, 0, 1))
    c = WL.mixc(c, P.hexf(BARK_D), np.clip((np.abs(y) - 0.84) / 0.05, 0, 1))
    lum = np.clip(cv.img.mean(axis=2) / max(1e-3, float(np.median(cv.img.mean(axis=2)))), 0.6, 1.25)
    cv.img = WL.mixc(cv.img, c * (row * (0.45 + 0.55 * lum))[..., None], m)
    cv.mul(1 - 0.34 * np.exp(-((d - w - 0.010) / 0.013) ** 2) - 0.20 * np.exp(-((d + 0.010) / 0.012) ** 2))
    cv.hgt = np.where(m > 0, 0.45 + 0.12 * (loz < 0.64), cv.hgt).astype(np.float32)


def lay_tape(width, bottom=None, edges=None, top=None, step=None, **kw):
    """bottom / edges / top: how far the tape's outer selvedge lies from that border (studs), None = no tape there."""
    def f(cv):
        if edges is not None and not cv.closed:
            tape(cv, np.where(cv.sv < ((bottom or 0) + width if bottom is not None else -1), -1.0, cv.edge - edges), cv.sv, width, step, **kw)
        if bottom is not None:
            tape(cv, cv.sv - bottom, cv.su, width, step, **kw)
        if top is not None:
            tape(cv, cv.H - cv.sv - top, cv.su, width, step, **kw)
    return f


def sprig(d, x, y, r, c, w, flip=1):
    """A small antler, thread by thread: the beam and three tines (two mirrored make the pair)."""
    def ln(pts):
        d.line([(x + flip * a * r, y - b * r) for a, b in pts], fill=c, width=w, joint="curve")
    ln(((0.06, -1.0), (0.10, -0.55), (0.42, -0.10), (0.66, 0.35), (0.60, 0.95)))
    ln(((0.14, -0.48), (0.10, -0.12), (0.18, 0.12)))
    ln(((0.44, -0.08), (0.30, 0.28), (0.36, 0.52)))
    ln(((0.64, 0.30), (0.92, 0.48), (1.00, 0.78)))


def lay_sprigs(sv, size, step, col, w=0.013, seed=2, margin=0.16):
    """A row of embroidered antler pairs over the hem."""
    def f(cv):
        def draw(d):
            r = random.Random(seed)
            n = max(1, int((cv.W - 2 * margin) / step))
            for k in range(n):
                su = (k - (n - 1) / 2) * step
                if abs(su) > cv.half_at(sv) - margin:
                    continue
                x, y = cv.px(su, sv + r.uniform(-0.006, 0.006))
                for s in (-1, 1):
                    sprig(d, x, y, size * cv.ppu, P.rgb8(P.hexf(col) * r.uniform(0.86, 1.02)), max(2, int(w * cv.ppu)), s)
                q = size * 0.22 * cv.ppu
                y += size * 1.05 * cv.ppu
                d.ellipse((x - q, y - q, x + q, y + q), fill=P.rgb8(P.hexf(ROWAN)))
        cv.overlay(draw, 0.6)
    return f


def lay_gathers(amount=0.16, period=0.10, top=True, bottom=True, seed=4):
    """Small gathers running out from a seam."""
    def f(cv):
        n = noise(cv, 0.15, seed)
        k = np.zeros_like(cv.sv)
        if top:
            k = np.maximum(k, np.clip(1 - (cv.H - cv.sv) / 0.30, 0, 1))
        if bottom:
            k = np.maximum(k, np.clip(1 - cv.sv / 0.30, 0, 1))
        cv.mul(1 + amount * k * np.sin(2 * math.pi * cv.su / period + 2.5 * n))
    return f


# ---------------------------------------------------------------------------------------------------------------
# leather, bark, antler


def lay_suede(amount=0.16, light=SUEDE_L, seed=6):
    """Brushed hide: cloudy nap, rubbed pale at the borders and on the folds."""
    def f(cv):
        a, b = noise(cv, 0.22, seed), noise(cv, 0.035, seed + 1)
        cv.mul(1 + amount * (0.7 * a + 0.4 * b))
        d = np.minimum(cv.sv, cv.H - cv.sv)
        if not cv.closed:
            d = np.minimum(d, np.clip(cv.edge, 0, None))
        mix(cv, np.clip(1 - d / 0.055, 0, 1) * np.clip(0.55 + 0.7 * a, 0, 1) * 0.55, light)
        mix(cv, np.clip(a - 0.25, 0, 1) * 0.45, light)
        cv.hgt = cv.hgt + 0.10 * b
    return f


def lay_boot(sole="#33231A"):
    """The foot (V 0 the heel, 1 the toe; U round it, 0 at the sole's right edge, 0.5 under the instep's middle): a dark sole, a welt
    with stitches, the leather going evenly darker down to it and over the toe. No patches: the points here are few and far apart."""
    def f(cv):
        k = cv.U * 13
        low = np.clip(np.minimum(k, 12 - k), 0, None)  # points up from the sole on the nearer side (the face past the 12th is the sole)
        n = noise(cv, 0.05, 9)
        k = np.clip((6.0 - low) / 5.0, 0, 1)
        cv.mul(1.10 - 0.34 * k)
        cv.mul(1 - 0.16 * np.clip((cv.V - 0.70) / 0.30, 0, 1) - 0.12 * np.clip((0.16 - cv.V) / 0.16, 0, 1) + 0.05 * n)
        mix(cv, np.clip((2.15 - low) / 0.25, 0, 1), sole)
        cv.hgt = np.where(low < 2.1, cv.hgt - 0.3, cv.hgt).astype(np.float32)
    return f


def lay_ankle(height, amount=0.20):
    """The shaft going evenly darker down to the ankle."""
    def f(cv):
        cv.mul(1 - amount * np.clip(1 - cv.sv / height, 0, 1) ** 1.3)
    return f


def lay_seams(lines, dark=0.55, light=1.24, stitch=BONE):
    """Curved seams: lines of (share of the half width, share of the height) points: a groove, a lit lip, saddle stitches."""
    def f(cv):
        for pts in lines:
            vs = [q[1] for q in pts]
            u = np.interp(cv.V, vs, [q[0] for q in pts]) * cv.half
            on = (cv.V > vs[0]) & (cv.V < vs[-1])
            d = cv.su - u
            cv.mul(1 - on * (1 - dark) * np.exp(-(d / 0.010) ** 2) + on * (light - 1) * np.exp(-((np.abs(d) - 0.024) / 0.012) ** 2))
            cv.hgt = cv.hgt - 0.5 * on * np.exp(-(d / 0.010) ** 2)
            if stitch:
                st = on & (np.abs(np.abs(d) - 0.034) < 0.0045) & (np.sin(cv.sv * 2 * math.pi / 0.046) > -0.2)
                mix(cv, st * 0.65, stitch, False)
    return f


def lay_tooled(su, sv, size, col=JERKIN_D, light=JERKIN_L):
    """A pair of antlers with a berry between them, tooled into the leather."""
    def f(cv):
        x, y = cv.px(su, sv)

        def draw(d):
            for c, o, w in ((light, 0.008, 0.028), (col, 0.0, 0.022)):
                for s in (-1, 1):
                    sprig(d, x + o * cv.ppu, y + o * cv.ppu, size * cv.ppu, P.rgb8(P.hexf(c)), max(2, int(w * cv.ppu * size / 0.2)), s)
        cv.overlay(draw, -0.7)
    return f


def lay_bark(wrap=(), seed=3):
    """Twisted withies: long fibres, dark cracks; wrap: (from, to) shares of the length bound with red thread."""
    def f(cv):
        n = P._stretched(cv, "v", 2, 18)
        cv.mul(0.72 + 0.62 * n)
        tw = np.sin(2 * math.pi * (cv.U * 2 + cv.V * cv.H / 0.17))
        cv.mul(1 + 0.24 * tw)
        cv.mul(1 - 0.55 * np.clip((0.18 - n) / 0.12, 0, 1))
        cv.hgt = cv.hgt + (0.45 * tw + 0.3 * n).astype(np.float32)
        for a, b in wrap:
            thread(cv, a, b)
    return f


def thread(cv, a, b, col=ROWAN, period=0.030):
    """Red thread wound round a stick between the shares a..b of its length."""
    m = np.clip(np.minimum(cv.V - a, b - cv.V) * cv.H / 0.008, 0, 1)
    s = np.sin(2 * math.pi * (cv.V * cv.H / period + cv.U))
    c = P.hexf(col)[None, None, :] * (0.86 + 0.34 * s)[..., None]
    cv.img = WL.mixc(cv.img, c, m)
    cv.hgt = np.where(m > 0.5, 0.45 + 0.3 * s, cv.hgt).astype(np.float32)
    cv.mul(1 - 0.35 * np.exp(-((cv.V - b) * cv.H / 0.015) ** 2) - 0.35 * np.exp(-((cv.V - a) * cv.H / 0.015) ** 2))


def lay_antler(wrap=(), root=0.30):
    """Antler: brown and pearled at the burr, grooves along the beam, pale to the polished tips (V 1)."""
    def f(cv):
        n = P._stretched(cv, "v", 1, 16)
        cv.mul(0.80 + 0.36 * n)
        g = np.sin(2 * math.pi * (cv.U * 5 + 0.25 * np.sin(cv.V * 9)))
        cv.mul(1 + 0.09 * g)
        p = noise(cv, 0.02, 4)
        mix(cv, np.clip(1 - cv.V / max(root, 1e-3), 0, 1) ** 1.2 * 0.72, "#7A5A3A")
        cv.mul(1 + 0.22 * p * np.clip(1 - cv.V / 0.5, 0, 1))
        mix(cv, np.clip((cv.V - 0.80) / 0.2, 0, 1) * 0.7, "#F4EBD2", False)
        cv.hgt = cv.hgt + (0.30 * g + 0.25 * p).astype(np.float32)
        for a, b in wrap:
            thread(cv, a, b)
    return f


def lay_berry(cv):
    """A rowan berry: a deep red ball, a lit top, the dark star of its calyx below (V 0)."""
    n = noise(cv, 0.012, 3)
    cv.mul(0.80 + 0.42 * np.clip(cv.V, 0, 1) + 0.06 * n)
    hi = np.exp(-((cv.V - 0.72) / 0.10) ** 2) * np.exp(-((np.abs(cv.U - 0.5) - 0.12) / 0.12) ** 2)
    mix(cv, hi * 0.65, "#F0A080", False)
    mix(cv, np.clip((0.10 - cv.V) / 0.05, 0, 1), BARK_D, False)


def lay_leaf(cv):
    """A rowan leaf: olive green going to rust at the tip, a pale vein."""
    n = noise(cv, 0.05, 6)
    cv.mul(1 + 0.18 * n)
    mix(cv, np.clip(cv.V - 0.45 + 0.35 * n, 0, 1) * 0.9, "#A4532A")
    v = np.exp(-(np.abs(cv.U - 0.5) / 0.035) ** 2)
    mix(cv, v * 0.6, LEAF_L, False)
    side = np.abs(np.sin((cv.V * 7 - np.abs(cv.U - 0.5) * 3) * math.pi))
    cv.mul(0.86 + 0.18 * side)


def lay_disc(cv):
    """A slice of antler (V 0 the rim, 1 the middle): the dark ring of the bark, rays, an engraved red ring."""
    cv.mul(1 + 0.12 * np.sin(cv.U * 2 * math.pi * 16) * np.clip(1 - cv.V, 0, 1))
    mix(cv, np.clip((0.30 - cv.V) / 0.06, 0, 1), "#6A4E34")
    m = np.exp(-((cv.V - 0.58) / 0.05) ** 2)
    mix(cv, m, ROWAN, False)
    cv.hgt = cv.hgt - 0.5 * m
    mix(cv, np.clip((cv.V - 0.88) / 0.05, 0, 1), ROWAN_D, False)


_ = (interp, lerp, ss)
