"""Cienisty Warg (postac.warg_cien, mountskin_warg_shadow): the beast of a night spirit, the dearest warg set. Signature: a great
crescent moon stands behind the saddle, clamped to both hips, its horns rise on both sides of the rider and past any cape;
violet-black lacquered sickle blades sweep back over the rump, a torn veil hangs under them. Silver rims part the dark layers,
runes let into lacquer glow (painted: the gear of a mount has no Neon; the look's own wisps and this paint carry the light).

  MG_LIBS=<scipy folder> LUNE=<lune> python -I warg_cien.py --variant v2 --out DIR [--only sheet,close,...] [--fast]

v1 = the bare crescent, v2 = with torn ribbons of the veil on its horns, v3 = the same moon held by forged clamps strapped to the saddle, forged
sickles, a low crescent cantle, fewer and bigger runes, an explicit map of what glows (`maps`). Saddle, girth, stirrups and the leather over the old red harness come from warg_baza.py."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import warg_baza as B  # noqa: E402
from warg_baza import CX, K, P, lay_grain, lay_panel, lay_seat_rim, leather, tall_collar  # noqa: E402
from kon_baza import lay_light_rim, lay_pads, lay_quilt, lay_tooled  # noqa: E402

LACQ, LACQ_L, LACQ_D = "#382547", "#664286", "#170E20"  # smoky violet-black (#231833 of Data/Cosmetics, lifted for the dusk)
SILVER, SILVER_E, SILVER_D = "#A9AEC6", "#EEF0FA", "#4C4F68"
GLOW, GLOW_E, GLOW_D = "#8A5CF6", "#E9DBFF", "#4A2F94"
VEIL, VEIL_L, VEIL_D = "#45265F", "#A070D2", "#1C1029"
HIDE, HIDE_D, HIDE_L, THREAD = "#332842", "#1F1829", "#6E5E8E", "#A79CC6"

for _s, _p in (("lacq", (0.36, 0.22, 0.0, 0.0)), ("moon", (0.38, 0.38, 0.0, 0.0)), ("veil", (0.86, 0.0, 0.0, 0.0)),
               ("night", (0.66, 0.0, 0.0, 0.0)), ("gleam", (0.55, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p


# ---------------------------------------------------------------------------------------------------------- painters
def segs(x, y, lines):
    """Distance to polylines."""
    d = np.full(np.broadcast(x, y).shape, 9.0)
    for pl in lines:
        for (ax, ay), (bx, by) in zip(pl, pl[1:]):
            l2 = (bx - ax) ** 2 + (by - ay) ** 2 + 1e-9
            t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / l2, 0, 1)
            d = np.minimum(d, np.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay)))
    return d


def tag(cv, key, k):
    """A map beside the colour (`ShadowWarg.maps`): "em" = what glows, "steel" = forged metal, "keen" = its polished edge."""
    old = cv.__dict__.get(key)
    cv.__dict__[key] = np.array(np.broadcast_to(k, cv.U.shape)) if old is None else np.maximum(old, k)


def shine(cv, d, w):
    """Light let into the lacquer: a white-violet core, a violet bed, a haze round it. d = distance from the line."""
    cv.img = L.mix(cv.img, GLOW_D, np.exp(-(d / (w * 3.4)) ** 2) * 0.75)
    cv.img = L.mix(cv.img, GLOW, smooth(w * 1.5, w * 0.9, d))
    cv.img = L.mix(cv.img, GLOW_E, smooth(w * 0.85, w * 0.30, d))
    cv.hgt = cv.hgt - 0.8 * smooth(w * 1.5, w, d)
    tag(cv, "em", smooth(w * 1.7, w * 0.9, d))


RUNES = ([[(0, -1), (0, 1)], [(0, 1), (0.6, 0.4)], [(0, 0.3), (0.6, -0.3)]], [[(-0.4, -1), (-0.4, 1)], [(-0.4, 0.2), (0.5, 1)], [(-0.4, 0.2), (0.5, -1)]],
         [[(0, -1), (0, 1)], [(-0.6, 0.4), (0, 1), (0.6, 0.4)]], [[(-0.5, -1), (-0.5, 1), (0.5, 0.3), (-0.5, -0.1)]], [[(0, -1), (0, 1)], [(-0.55, 0.45), (0.55, -0.45)]],
         [[(-0.5, -1), (0.5, 0), (-0.5, 1)], [(0.5, -1), (0.5, 1)]], [[(0, 1), (0.5, 0.35), (0, -0.3), (-0.5, 0.35), (0, 1)], [(0, -0.3), (0, -1)]])


def runes(size, v0, v1, gap, seed=1, at=0.0, line=None):
    """Polylines (across, along) in studs from the facet's middle: runes in a row along it, with a fine line beside them."""
    r = np.random.default_rng(seed)
    out, y, last = [], v0 + size, -1
    while y + size < v1:
        k = int(r.integers(len(RUNES)))
        k = (k + 1) % len(RUNES) if k == last else k
        out += [[(at + a * size * 0.62, y + b * size * 0.62) for a, b in pl] for pl in RUNES[k]]
        last, y = k, y + 2 * size + gap
    return out


#  the ring of a blade: 0 the outer edge, 1-2 its broad face, 3 the inner edge, 4 the back
F0, F1 = 0.2, 0.4


def lay_blade(seed=1, rune=None, line=0.5, face=0.3, rim=1.0, w=0.011, glint=0.55, inner_rim=1.0, outer_rim=1.0):
    """Lacquer on a sickle blade: smoky, lit along the ridge, both ground edges silver. `rune` = (size, from, to, gap) along the
    face in fractions of it; `line` = where a glowing line runs across the face (None = none); face = its width in studs."""
    def f(cv):
        r = np.random.default_rng(seed + 90)
        n = P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.24), r)
        q = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), r)
        cv.img = L.mix(np.broadcast_to(P.hexf(LACQ), cv.img.shape).astype(np.float32), LACQ_L, 0.55 * smooth(0.0, 0.8, n) + 0.05 * q)
        cv.img = L.mix(cv.img, LACQ_D, 0.75 * smooth(0.0, -0.8, n) + 0.55 * smooth(0.30, 0.0, cv.V))
        a = (cv.U - F0) / (F1 - F0)  # 0..1 across the face
        cv.img = L.mix(cv.img, "#8C76C4", glint * np.exp(-((a - 0.10 - 0.06 * n) / 0.10) ** 2))  # the ridge catches the sky
        back = smooth(0.62, 0.68, cv.U) * smooth(0.99, 0.95, cv.U)
        cv.img = L.mix(cv.img, LACQ_L, 0.45 * back)
        cv.img = L.mix(cv.img, "#8C76C4", 0.5 * np.exp(-((cv.U - 0.80) / 0.02) ** 2))
        x = (a - 0.5) * face
        if rune:
            shine(cv, segs(x, cv.sv, runes(rune[0], rune[1] * cv.H, rune[2] * cv.H, rune[3], seed)), w)
        if line is not None:
            t = np.clip((cv.V - 0.06) / 0.88, 0, 1)
            on = np.where((a > -0.3) & (a < 1.3), 0, 9.0)
            shine(cv, np.abs(x - (line - 0.5) * face) + on + 0.05 * smooth(0.06, 0.0, t) + 0.05 * smooth(0.96, 1.0, t), w * 0.75)
        # the two ground edges: broad on the outer one
        for u, k in ((0.0, 0.085 * outer_rim), (0.6, 0.060 * inner_rim)):
            d = np.minimum(np.abs(cv.U - u), np.abs(cv.U - u - 1)) / k + 0.10 * q
            cv.img = L.mix(cv.img, "#0E0A16", 0.8 * np.exp(-((d - 1.25) / 0.20) ** 2))
            cv.img = L.mix(cv.img, SILVER, smooth(1.1, 0.95, d) * rim)
            cv.img = L.mix(cv.img, SILVER_E, smooth(0.75, 0.25, d) * np.clip(0.72 + 0.4 * n, 0.2, 1) * rim)
            cv.hgt = cv.hgt + 0.5 * smooth(1.1, 0.95, d)
        # scratches
        for _ in range(int(cv.H * 7)):
            u, v = r.uniform(0.02, 0.6), r.uniform(0.05, 0.95)
            d = np.abs((cv.U - u) * cv.W - (cv.V - v) * cv.H * r.uniform(-0.6, 0.6))
            cv.img = L.mix(cv.img, "#A596C8", smooth(0.006, 0.002, d) * smooth(0.05, 0.02, np.abs(cv.V - v) * cv.H) * 0.5)
    return f


def lay_moon_runes(at=(0.165, 0.250, 0.415, 0.500, 0.585, 0.745), size=0.195, w=0.021, face=0.36):
    """Six big runes a side, clear of the two bands: readable from the player's camera."""
    def f(cv):
        x = ((cv.U - F0) / (F1 - F0) - 0.5) * face
        lines = [[(p * size * 0.62, v * cv.H + q * size * 0.62) for p, q in pl] for v, k in zip(at, (6, 0, 3, 5, 2, 1)) for pl in RUNES[k]]
        shine(cv, segs(x, cv.sv, lines), w)
    return f


def lay_moonlit(width):
    """The moon's inner half: pale moon metal with three craters, fine scratches and an engraved scale along the inner edge; the back
    carries a line of light. width(V) = the blade's real width there in studs (the canvas is even, the horn is not)."""
    def f(cv):
        r = np.random.default_rng(77)
        n = P.value_noise(cv.h, cv.w, max(5, cv.ppu * 0.30), r)
        cv.img = L.mix(cv.img, "#6A48A8", 0.35 * smooth(0.12, 0.18, cv.U) * smooth(0.41, 0.36, cv.U))
        k = smooth(0.397, 0.403, cv.U) * smooth(0.665, 0.655, cv.U)
        half = 0.36 * width(cv.V)
        x, y = (cv.U - 0.5) / 0.2 * half, cv.sv  # studs from the middle of the pale band, along it
        inn = np.abs(cv.U - 0.6) / 0.2 * half  # from its inner edge
        c = L.mix(np.broadcast_to(P.hexf("#CFC6EE"), cv.img.shape).astype(np.float32), "#E8E2FA", smooth(0.40, 0.56, cv.U + 0.02 * n))
        c = L.mix(c, "#C3B7E6", 0.35 * smooth(0.1, 0.7, n) * smooth(0.54, 0.44, cv.U))
        h = 0 * x
        for i in range(34):  # scratches: thin, straight, each with a lit lip
            p, q, ln, g = r.uniform(-0.12, 0.12), r.uniform(0.05, 0.95) * cv.H, r.uniform(0.06, 0.20), r.uniform(-0.9, 0.9)
            u, v = (x - p) * math.cos(g) - (y - q) * math.sin(g), (x - p) * math.sin(g) + (y - q) * math.cos(g)
            on = smooth(ln, ln * 0.6, np.abs(v))
            c = L.mix(c, "#8677B8", 0.75 * on * smooth(0.0050, 0.0022, np.abs(u)))
            c = L.mix(c, "#FFFFFF", 0.8 * on * smooth(0.0045, 0.0020, np.abs(u - 0.0075)))
        for v, p, d in ((0.286, -0.020, 0.066), (0.475, -0.012, 0.050), (0.560, 0.012, 0.024), (0.775, -0.004, 0.034), (0.430, 0.030, 0.016)):  # craters
            u, w = x - p, y - v * cv.H
            e, up = np.hypot(u, w), (0.6 * u + 0.8 * w) / np.maximum(np.hypot(u, w), 1e-6)
            c = L.mix(c, "#B4A6DC", smooth(d, d - 0.006, e))
            c = L.mix(c, "#7564AE", smooth(d, d - 0.005, e) * smooth(d * 0.62, d * 0.86, e) * smooth(-0.1, 0.8, up))
            c = L.mix(c, "#FFFFFF", smooth(d, d - 0.005, e) * smooth(d * 0.70, d * 0.88, e) * smooth(0.0, 0.8, -up))
            c = L.mix(c, "#FFFFFF", 0.9 * np.exp(-((e - d - 0.006) / 0.005) ** 2) * smooth(-0.4, 0.6, up))
            h = h - 0.9 * smooth(d, d * 0.75, e) + 0.6 * np.exp(-((e - d - 0.004) / 0.008) ** 2)
        line = np.minimum(np.abs(inn - 0.040) + 9 * (cv.U > 0.6), 9)
        tick = np.abs(np.modf(y / 0.16)[0] - 0.5) * 0.16 + 9 * ((inn < 0.044) | (inn > 0.072) | (cv.U > 0.6))
        cut = np.maximum(smooth(0.0105, 0.0060, line), 0.85 * smooth(0.0085, 0.0045, tick))
        c = L.mix(c, "#FFFFFF", 0.8 * np.exp(-((np.abs(line) - 0.015) / 0.004) ** 2))
        c = L.mix(c, "#4B3A80", 0.92 * cut)
        cv.img = cv.img * (1 - k[..., None]) + c * k[..., None]
        cv.mul(1 - 0.75 * np.exp(-((cv.U - 0.398) / 0.007) ** 2))
        cv.hgt = cv.hgt * (1 - k) + k * (h - 0.9 * cut)
        t = smooth(0.04, 0.10, cv.V) * smooth(0.95, 0.88, cv.V)
        shine(cv, np.abs(cv.U - 0.79) * cv.W + 0.1 * (1 - t), 0.014)
        tag(cv, "pale", k * (1 - cut))
    return f


#  the ring of a sickle: 0 the cutting edge, 1 the ridge where its bevel starts, 2-3 the chamfer of the spine, 4 the spine's foot, 5 the back
def lay_sickle(seed=1, line=None):
    """Forged: a broad ground bevel with a white cutting edge, blued steel with hammer marks above it, a thick spine rubbed bright on its
    corners, soot at the tang. V 0 = the tang, 1 = the tip."""
    def f(cv):
        r = np.random.default_rng(seed + 300)
        n = P.value_noise(cv.h, cv.w, max(5, cv.ppu * 0.10), r)
        q = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.02), r)
        u = cv.U * 6
        full = lambda c: np.broadcast_to(P.hexf(c), cv.img.shape).astype(np.float32)  # noqa: E731
        # blued steel, hammered
        g = np.stack([r.uniform(1, 4, 60), r.uniform(0, 1, 60) * cv.H], 1)
        ham = np.full(cv.U.shape, 9.0)
        for a, b in g:
            ham = np.minimum(ham, np.hypot((u - a) * 0.15, cv.sv - b))
        c = L.mix(full("#4B3A70"), "#2A1E42", 0.8 * smooth(0.075, 0.02, ham) + 0.2 * q)
        c = L.mix(c, "#8A79B4", 0.65 * np.exp(-((ham - 0.078) / 0.018) ** 2))
        c = L.mix(c, "#241A36", smooth(3.9, 4.1, u))
        hgt = 0.8 * smooth(0.02, 0.085, ham) * (u < 4)
        for at, wd, cl, am in ((2.0, 0.14, "#8B90AE", 0.75), (3.0, 0.17, "#AEB3CE", 0.85), (4.0, 0.12, "#6D7190", 0.6)):  # corners rubbed bright
            c = L.mix(c, cl, am * smooth(wd, wd * 0.45, np.abs(u - at) + 0.05 * n))
        # the ground bevel (and its narrow twin on the back)
        grind = 0.5 + 0.5 * np.sin(cv.sv * 150 + 5 * q + 2.5 * u)
        for lo, on in ((u, smooth(0.985, 0.965, u)), ((6 - u) * 2.2, smooth(0.985, 0.965, (6 - u) * 2.2))):
            b = L.mix(full("#34384F"), "#5C6382", smooth(1.0, 0.42, lo + 0.12 * n))
            b = L.mix(b, "#565B7C", 0.22 * grind * smooth(0.36, 0.55, lo))
            b = L.mix(b, "#3A3D58", 0.8 * np.exp(-((lo - 0.37) / 0.030) ** 2))
            b = L.mix(b, "#FFFFFF", smooth(0.33, 0.27, lo + 0.02 * q))
            c = c * (1 - on[..., None]) + b * on[..., None]
            hgt = hgt * (1 - on)
            tag(cv, "keen", on * smooth(0.38, 0.30, lo))
        c = L.mix(c, "#120C1C", 0.9 * smooth(0.10, 0.03, np.abs(u - 1.04)))
        cv.img, cv.hgt = c, hgt - 0.7 * smooth(0.10, 0.03, np.abs(u - 1.04))
        for _ in range(4):  # nicks of the edge
            v = r.uniform(0.40, 0.95) * cv.H
            cv.img = L.mix(cv.img, "#4A4E6A", smooth(0.010, 0.005, np.abs(cv.sv - v) + 0.035 * u) * (u < 1))
        if line is not None:
            t = smooth(0.35, 0.40, cv.V) * smooth(0.88, 0.80, cv.V)
            shine(cv, np.abs(u - 1.5) * 0.13 + 0.2 * (1 - t), 0.011)
        tang = smooth(0.315, 0.300, cv.V)[..., None]  # black iron before the ferrule
        iron = L.mix(L.mix(full("#4A4760"), "#262233", smooth(-0.3, 0.6, n)), "#A2A6BE", 0.8 * smooth(0.14, 0.05, np.abs(np.modf(u + 0.5)[0] - 0.5)) * (u > 1.5) * (u < 4.5))
        cv.img = cv.img * (1 - tang) + iron * tang
        cv.keen = cv.keen * (1 - tang[..., 0])
        tag(cv, "keen", 0.45 * smooth(0.20, 0.10, np.abs(u - 3)) * (1 - tang[..., 0]))
        tag(cv, "steel", np.ones_like(cv.U))
    return f


def lay_forged(seed=1):
    """Black iron of the clamps: hammered, its rims rubbed to silver."""
    def f(cv):
        r = np.random.default_rng(seed + 400)
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.035), r)
        cv.img = L.mix(np.broadcast_to(P.hexf("#6E7390"), cv.img.shape).astype(np.float32), "#4A4B66", 0.45 * smooth(-0.1, 0.7, n))
        cv.img = L.mix(cv.img, "#A9AEC8", 0.5 * smooth(-0.1, -0.7, n))
        d = np.minimum(cv.sv, cv.H - cv.sv)
        cv.img = L.mix(cv.img, "#1B1626", 0.8 * np.exp(-((d - 0.040) / 0.007) ** 2))
        cv.img = L.mix(cv.img, "#E2E6F6", smooth(0.026, 0.018, d) * smooth(0.003, 0.007, d))  # (its very ends are the cut sides: plain iron)
        cv.hgt = 0.5 * n + smooth(0.034, 0.024, d)
        tag(cv, "steel", np.ones_like(cv.U))
    return f


def lay_tint(col="#A79CC6"):
    """Brown threads and rubs of the base's painters turned into this set's cold ones."""
    def f(cv):
        k = smooth(0.0, 0.03, cv.img[..., 0] - cv.img[..., 2])[..., None]
        lum = cv.img.mean(2, keepdims=True)
        c = P.hexf(col)
        cv.img = cv.img * (1 - k) + c[None, None] / c.mean() * lum * k
    return f


def lacquer(seed, dens=1.0, **kw):
    return dict(kind="cloth", col=LACQ, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=dens, layers=[lay_blade(seed, **kw)])


def lay_silver(seed=1, dark=0.35):
    """Old silver: smoky in the hollows, a rubbed bright ridge."""
    def f(cv):
        r = np.random.default_rng(seed + 20)
        n = P.value_noise(cv.h, cv.w, max(5, cv.ppu * 0.12), r)
        q = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.03), r)
        cv.img = L.mix(np.broadcast_to(P.hexf(SILVER), cv.img.shape).astype(np.float32), SILVER_D, dark * smooth(0.0, 0.8, n) + 0.12 * q)
        cv.img = L.mix(cv.img, SILVER_E, 0.6 * smooth(0.1, -0.7, n))
        cv.img = L.mix(cv.img, "#8F83C0", 0.20 * smooth(-0.2, 0.6, q))
    return f


def silver(seed=1, layers=(), dens=1.0, dark=0.35):
    return dict(kind="cloth", col=SILVER, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.10, density=dens, layers=[lay_silver(seed, dark)] + list(layers))


def lay_engraved(lines, w=0.012, glow=False):
    """Lines cut into the metal and blackened (or filled with light): polylines in studs from the middle."""
    def f(cv):
        d = segs(cv.su, cv.sv - cv.H / 2, lines)
        if glow:
            return shine(cv, d, w)
        k = smooth(w, w * 0.55, d)
        cv.img = L.mix(cv.img, "#1A1428", k * 0.92)
        cv.img = L.mix(cv.img, SILVER_E, np.exp(-((d - w * 1.6) / (w * 0.4)) ** 2) * 0.5)
        cv.hgt = cv.hgt - 1.3 * k
    return f


def lay_phases(n=7, r=0.040, pitch=0.122):
    """The moon's phases along a bow: from the new moon to the full one and back, in silver."""
    def f(cv):
        y = cv.sv - cv.H * 0.56
        cv.img = L.mix(cv.img, LACQ_D, 0.88 * smooth(0.032, 0.040, np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge)))
        for i in range(n):
            k = i - (n - 1) // 2  # (small, close and without light: five big ones read as a face under two ears)
            x = cv.su - k * pitch
            d = np.hypot(x, y)
            disc = smooth(r + 0.004, r - 0.004, d)
            bite = smooth(r * 0.92 + 0.004, r * 0.92 - 0.004, np.hypot(x + np.sign(k) * r * (0, 1.05, 0.50, 0)[abs(k)], y)) if k % 3 else abs(k) / 3
            lit = disc * (1 - bite)
            cv.img = L.mix(cv.img, SILVER_E, lit)
            cv.img = L.mix(cv.img, "#7A6BA8", np.exp(-((d - r) / 0.005) ** 2) * 0.9)
            cv.hgt = cv.hgt + 0.8 * lit
    return f


def lay_veil(seed=1, bright=1.0):
    """Thin cloth: dark by the back, paler and smokier toward the torn hem (V 0), small stars, long soft folds, frayed threads."""
    def f(cv):
        r = np.random.default_rng(seed + 60)
        lo = P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.20), r)
        q = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.022), r)
        fold = 0.5 + 0.5 * np.sin(cv.U * cv.W * 21 + 2.4 * lo + 2.0 * cv.V)
        cv.img = L.mix(np.broadcast_to(P.hexf(VEIL), cv.img.shape).astype(np.float32), VEIL_D, 0.75 * (1 - fold) * 0.8 + 0.25 * smooth(0.6, 1.0, cv.V))
        cv.img = L.mix(cv.img, VEIL_L, bright * (0.60 * smooth(0.60, 0.0, cv.V + 0.10 * lo) * (0.45 + 0.55 * fold) + 0.10 * fold))
        cv.mul(1 + 0.07 * q)
        thr = np.abs(np.sin(cv.U * cv.W * 160 + 3 * q))  # threads, loose at the hem
        cv.mul(1 - 0.30 * smooth(0.35, 0.0, cv.V) * smooth(0.45, 0.1, thr))
        hem = smooth(0.095, 0.070, cv.V + 0.010 * q)  # a silver thread sewn along the shreds: it draws the hem at dusk
        cv.img = L.mix(cv.img, "#F2F0FF", 0.95 * hem * bright)
        cv.img = L.mix(cv.img, "#8F7FC4", 0.6 * hem * smooth(0.4, 0.9, np.sin(cv.U * cv.W * 190)) * bright)
        tag(cv, "hem", hem * bright)
        for _ in range(int(cv.W * cv.H * 16)):  # stars
            u, v, s = r.uniform(0.03, 0.97), r.uniform(0.12, 0.97), r.choice((0.006, 0.008, 0.013))
            d = np.hypot((cv.U - u) * cv.W, (cv.V - v) * cv.H)
            cv.img = L.mix(cv.img, "#D9CCFF", np.exp(-(d / s) ** 2) * (0.9 if s > 0.01 else 0.6) * bright)
        cv.hgt = 0.8 * fold + 0.06 * q
    return f


def lay_gem():
    """A cut moonstone: pale core, violet rims of the facets."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), np.random.default_rng(7))
        a = np.abs(np.modf(cv.U * 4)[0] - 0.5) * 2
        cv.img = L.mix(np.broadcast_to(P.hexf(GLOW), cv.img.shape).astype(np.float32), GLOW_E, np.clip(0.25 + 0.75 * np.exp(-((cv.V - 0.55) / 0.28) ** 2) - 0.45 * a + 0.2 * n, 0, 1))
        cv.img = L.mix(cv.img, "#FFFFFF", 0.7 * smooth(0.93, 1.0, a))
    return f


def lay_chain(n=9):
    def f(cv):
        y = np.modf(cv.V * n + 0.5 * (np.modf(cv.U * 2)[0] > 0.5))[0]
        d = np.abs(y - 0.5) * 2
        cv.img = L.mix(np.broadcast_to(P.hexf(SILVER), cv.img.shape).astype(np.float32), SILVER_E, smooth(0.6, 0.1, d) * 0.8)
        cv.img = L.mix(cv.img, "#1D182B", smooth(0.70, 0.92, d))
        cv.hgt = cv.hgt + smooth(0.95, 0.5, d)
    return f


def lay_mask(face=0.36):
    """The face plate: a smoky dome with a silver ridge, brows of light, runes on the nose. V 0 = the nose, U across."""
    def f(cv):
        lay_blade(33, line=None, glint=0.0, rim=0.0)(cv)
        x, y = cv.su, cv.sv
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.10), np.random.default_rng(8))
        shine(cv, segs(np.abs(x), y, [[(0.10, 0.30 * cv.H), (0.15, 0.44 * cv.H), (0.20, 0.56 * cv.H), (0.17, 0.72 * cv.H), (0.07, 0.80 * cv.H)]]), 0.011)
        shine(cv, segs(np.abs(x), y, [[(0.10, 0.12 * cv.H), (0.055, 0.20 * cv.H), (0.10, 0.28 * cv.H)]]), 0.009)
        r = np.abs(x) + 0.004 * n
        cv.img = L.mix(cv.img, "#0E0A16", 0.8 * np.exp(-((r - 0.040) / 0.010) ** 2))
        cv.img = L.mix(cv.img, SILVER, smooth(0.034, 0.028, r))
        cv.img = L.mix(cv.img, SILVER_E, smooth(0.016, 0.006, r))
        cv.hgt = cv.hgt + smooth(0.034, 0.020, r)
        d = np.minimum(np.minimum(cv.edge, y), cv.H - y)
        cv.img = L.mix(cv.img, "#0E0A16", 0.8 * np.exp(-((d - 0.085) / 0.012) ** 2))
        cv.img = L.mix(cv.img, SILVER, smooth(0.078, 0.070, d))
        cv.img = L.mix(cv.img, SILVER_E, smooth(0.060, 0.040, d) * np.clip(0.6 + 0.5 * n, 0, 1))
        cv.hgt = cv.hgt + 0.7 * smooth(0.078, 0.070, d)
    return f


def moon_wolf(d, at):
    """Tooled into the flap: a crescent lying on its back, a wolf sits in it and howls."""
    out = [(0.5 + 0.50 * math.cos(a), 0.42 + 0.42 * math.sin(a)) for a in np.radians(np.linspace(-205, 25, 40))]
    inn = [(0.5 + 0.415 * math.cos(a), 0.57 + 0.42 * math.sin(a)) for a in np.radians(np.linspace(25, -205, 40))]
    d.polygon([at(x, y) for x, y in out + inn], fill=255)
    wolf = [(0.30, 0.20), (0.24, 0.30), (0.25, 0.42), (0.31, 0.54), (0.36, 0.62), (0.37, 0.72), (0.40, 0.79), (0.38, 0.90), (0.46, 0.87), (0.52, 0.93), (0.61, 1.05), (0.67, 1.10),
            (0.70, 1.07), (0.65, 0.95), (0.665, 0.945), (0.745, 1.005), (0.755, 0.965), (0.68, 0.86), (0.62, 0.78), (0.62, 0.68), (0.645, 0.60), (0.63, 0.50), (0.62, 0.36),
            (0.635, 0.22), (0.68, 0.19), (0.56, 0.17), (0.55, 0.32), (0.50, 0.38), (0.49, 0.26), (0.52, 0.18)]
    d.polygon([at(x, y) for x, y in wolf], fill=255)


def moon_cut(d, at):
    w = int(0.016 * at.s)
    d.line([at(0.50, 0.86), at(0.56, 0.90)], fill=255, width=w)
    d.line([at(0.34, 0.24), at(0.40, 0.36), at(0.46, 0.38)], fill=255, width=w)


def styles():
    st = B.base_styles()
    st["moon"] = dict(lacquer(1), layers=[lay_blade(1, None, None, 0.36), lay_moon_runes(), lay_moonlit(moon_width)])
    for k in range(3):
        st["sick%d" % k] = dict(lacquer(1), layers=[lay_sickle(10 + k, 1 if k != 1 else None)])
    st["forged"] = dict(lacquer(1), layers=[lay_forged(5)])
    for k in range(3):
        st["lame%d" % k] = lacquer(20 + k, 1.1, line=0.34, face=0.22, w=0.012)
    st["mask"] = dict(kind="cloth", col=LACQ, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, layers=[lay_mask()])
    st["silver"] = silver(3)
    st["silverd"] = silver(4, dark=0.75)
    st["cres"] = silver(5, dark=0.25)
    st["disc"] = silver(6, [lay_engraved([[(math.cos(a) * 0.20, math.sin(a) * 0.20) for a in np.linspace(0, 2 * math.pi, 40)]], 0.010),
                            lay_engraved([[(math.cos(a) * 0.10 + 0.03, math.sin(a) * 0.10) for a in np.linspace(1.0, 2 * math.pi - 1.0, 24)],
                                          [(math.cos(a) * 0.075 + 0.065, math.sin(a) * 0.075) for a in np.linspace(1.35, 2 * math.pi - 1.35, 20)]], 0.012, True)], dens=1.4)
    st["gem"] = dict(kind="cloth", col=GLOW, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, layers=[lay_gem()])
    st["chain"] = silver(7, [lay_chain()])
    st["ribbon"] = dict(st["veil"] if "veil" in st else {}, kind="cloth", col=VEIL, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, layers=[lay_veil(5)])
    st["claw"] = dict(kind="cloth", col=LACQ, weave=0.0, mottle=0.15, fold_amount=0.0, edge_light=0.0, layers=[lay_silver(8, 0.9)])
    st["veil"] = dict(kind="cloth", col=VEIL, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=0.95, layers=[lay_veil(1)])
    st["under"] = dict(st["veil"], density=0.75, layers=[lay_veil(3, 0.55)])
    st["veilin"] = dict(st["veil"], density=0.4, layers=[lay_veil(2, 0.35)])
    lea = lambda c, s, lay=(), rub=0.35, **kw: leather(c, s, layers=list(lay), rub=rub, rub_col=HIDE_L, stitch=False, **kw)  # noqa: E731
    grain = dict(col=HIDE_L)
    st["strap"] = lea(HIDE_D, 4)
    st["holdstrap"] = lea("#4A3B62", 6, [L.lay_stitches((0.018,), ends=False, col="#C4BBDD", seed=9)])
    st["belt"] = lea("#3A2D4C", 5, [lay_light_rim(0.05, HIDE_L), L.lay_stitches((0.030,), ends=False, col=THREAD, seed=3)])
    st["collar"] = lea(HIDE, 52, [lay_grain(0.042, 2, tall=tall_collar, **grain), L.lay_stitches((0.06, 0.09), col=THREAD, seed=7)])
    st["crupper"] = lea(HIDE_D, 54, [lay_grain(0.042, 5, **grain), lay_light_rim(0.05, HIDE_L)])
    st["apron"] = lea(HIDE, 53, [lay_grain(seed=3, **grain), L.lay_stitches((0.085,), col=THREAD, seed=8)])
    for sd in (-1, 1):
        st["flap%d" % sd] = lea("#3D3050", 3, [lay_grain(seed=4, **grain), L.lay_stitches((0.15,), seed=4, col=THREAD), lay_panel(-sd, col="#241B31", rub="#6A5886"), lay_tint(),
                                lay_tooled(-sd, moon_wolf, moon_cut, box=(-0.330, 0.165, 0.20, 0.77), ground="#140E1E", raised="#8D86B4"), lay_light_rim(col="#8478A8")], 0.25)
    st["seat"] = lea("#2C213B", 1, [lay_pads()])
    st["padded"] = lea("#2C213B", 2, [lay_quilt()])
    st["seatrim"] = leather(HIDE_D, 6, layers=[lay_seat_rim("#7F6FA2")], stitch=False, rub=0.0)
    st["girth"] = lea("#281F36", 14, [B.lay_band()], 0.25)
    st["stirrupstrap"] = lea("#4A3B62", 15, [L.lay_stitches((0.026,), ends=False, col="#C4BBDD", seed=8), B.lay_holes()], 0.45)
    st["fender"] = lea(HIDE, 16, [L.lay_stitches((0.045,), col=THREAD, seed=9), lay_light_rim(col="#8478A8")])
    st["bowrim"] = silver(9, [lambda cv: setattr(cv, "img", L.mix(cv.img, "#2A2438", 0.85 * smooth(0.25, 0.15, np.abs(cv.V - 0.5))))], dark=0.2)  # (black iron in the middle)
    st["cantle"] = silver(10, [lay_phases()])
    st["pommel"] = dict(silver(11), layers=[lay_silver(11), lay_crown()])
    st["stirrup"] = dict(silver(12), layers=[lay_silver(12, 0.9), lambda cv: cv.mul(np.full_like(cv.V, 0.55))])
    st["tread"] = dict(silver(13), layers=[lay_silver(13, 1.0), lambda cv: cv.mul(np.full_like(cv.V, 0.42))])
    st["buckle"] = st.get("buckle", silver(14))
    return st


def lay_crown():
    """The knob: smoky silver, one smooth ring of light let into a lacquered belt, a moon-pale crown."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.10), np.random.default_rng(12))
        belt = smooth(0.665, 0.680, cv.V) * smooth(0.925, 0.910, cv.V)
        cv.img = L.mix(cv.img, LACQ_D, 0.95 * belt)
        for v in (0.665, 0.925):
            cv.img = L.mix(cv.img, "#120C1C", 0.7 * np.exp(-((np.abs(cv.V - v) - 0.030) / 0.008) ** 2))
            cv.img = L.mix(cv.img, "#F2F4FC", smooth(0.024, 0.016, np.abs(cv.V - v)))
        cv.img = L.mix(cv.img, "#BDB3DE", smooth(0.950, 0.965, cv.V) * (0.8 + 0.2 * n))
        shine(cv, np.abs(cv.V - 0.795) * cv.H, 0.021)
    return f


# ---------------------------------------------------------------------------------------------------------- the set
def spline(pts, n):
    """n points at even steps along a Catmull-Rom curve through `pts`."""
    p = np.asarray(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, 16, endpoint=False):
            out.append(0.5 * ((2 * p[i]) + (-p[i - 1] + p[i + 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t ** 2 + (-p[i - 1] + 3 * p[i] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    out = np.array(out + [p[-2]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))])
    return np.stack([np.interp(np.linspace(0, s[-1], n), s, out[:, k]) for k in range(out.shape[1])], -1)


_sharpen = L.Baked.sharpen


def sharpen(self, me):
    """Pieces with `crease` keep hard edges along those columns: the ridge and the spine of a sickle, whatever their angle."""
    _sharpen(self, me)
    if "sharp_edge" not in me.attributes:
        return
    e = np.zeros(len(me.edges) * 2, int)
    me.edges.foreach_get("vertices", e)
    e = np.sort(e.reshape(-1, 2), 1)
    v = np.zeros(len(e), bool)
    me.attributes["sharp_edge"].data.foreach_get("value", v)
    for i, p in enumerate(self.st.pieces):
        cols = getattr(p, "crease", None)
        if cols:
            b, c = int(np.nonzero(self.piece == i)[0][0]), len(p.rows[0])
            v |= (e[:, 0] >= b) & (e[:, 1] < b + c * len(p.rows)) & (e[:, 1] - e[:, 0] == c) & np.isin((e[:, 0] - b) % c, cols)
    me.attributes["sharp_edge"].data.foreach_set("value", v)


L.Baked.sharpen = sharpen


_export = L.Baked.export


def export(self, path, pngs):
    """The GLB with an emissive map as well (colour x `_emisja`): Studio's importer turns it into SurfaceAppearance.EmissiveMaskContent."""
    import io
    import json
    import struct
    from PIL import Image
    n = _export(self, path, pngs)
    mask = pngs[0].replace("_atlas", "_emisja")
    if not os.path.exists(mask):
        return n
    k = np.asarray(Image.open(mask).convert("L"), np.float32)[..., None] / 255
    png = io.BytesIO()
    Image.fromarray((np.asarray(Image.open(pngs[0]).convert("RGB"), np.float32) * k + 0.5).astype(np.uint8), "RGB").save(png, "PNG", optimize=True)
    png = png.getvalue()
    data = open(path, "rb").read()
    size = struct.unpack("<I", data[12:16])[0]
    g, blob = json.loads(data[20:20 + size]), data[20 + size + 8:]
    blob = blob[:struct.unpack("<I", data[20 + size:24 + size])[0]]
    g["bufferViews"].append(dict(buffer=0, byteOffset=len(blob), byteLength=len(png)))
    blob += png + b"\0" * (-len(png) % 4)
    g["buffers"][0]["byteLength"] = len(blob)
    g["images"].append(dict(bufferView=len(g["bufferViews"]) - 1, mimeType="image/png", name="emissive"))
    tex = dict(g["textures"][0], source=len(g["images"]) - 1)
    g["textures"].append(tex)
    g["materials"][0].update(emissiveTexture=dict(index=len(g["textures"]) - 1), emissiveFactor=[1.0, 1.0, 1.0])
    j = json.dumps(g, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(j) + 8 + len(blob)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(blob), b"BIN\0") + blob)
    return n


L.Baked.export = export


def moon_width(v):
    """The real width of the great crescent at v 0 (the hip) .. 1 (the point of the horn)."""
    a, i, _ = ShadowWarg.moon_edges(ShadowWarg, 1, 40)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff((a + i) / 2, axis=0), axis=1))])
    return np.interp(v, s / s[-1], np.linalg.norm(i - a, axis=1))


class ShadowWarg(B.WargSet):
    def __init__(self, variant):
        super().__init__()
        self.variant = variant

    def cantle(self):
        """Low in the middle, two horns at the sides: a crescent on its back. A long cloak swings through its middle in the gallop, there it is no higher than
        the seat; its horns stand where the cloak is further back."""
        ph = np.radians(np.linspace(-75, 75, 11))
        co, si = np.cos(ph), np.sin(ph)
        f = np.abs(si) / si.max()
        y = 3.80 + 0.150 * smooth(0.35, 0.80, f) - 0.10 * smooth(0.86, 1.0, f)
        lean = math.tan(math.radians(-5))
        cb = self.br(0.95 + 0.10 * co, np.degrees(ph) * 0.66, 0.075)[0]
        ct = np.stack([0.60 * si, y, 0.95 + 0.11 * co + (y - 3.3) * lean], -1)
        self.bow("cantle", cb, ct, unit(np.stack([si, 0 * si - lean, co * 0.8], -1)), 0.030, 6.0)
        self.cantle_top, self.cantle_base = ct, cb

    # ------------------------------------------------------------------------------------------------ small parts
    def blade(self, name, a, b, out, thick, slot, style, bind, part, share=None, dens=1.0, bevel=0.24, back=0.5, inner=None):
        """A sickle of real thickness between its two edges: a = the outer edge, b = the inner one (points along it), out = which
        way its face looks. Two ground bevels, a flat face, a low back; both ends run out to points."""
        a, b, out = np.asarray(a, float), np.asarray(b, float), np.broadcast_to(np.asarray(out, float), np.shape(a))
        th = np.broadcast_to(thick, len(a))
        mid = (a + b) / 2
        d = np.gradient(mid, axis=0)
        w = b - a
        n = unit(np.cross(d, w))
        n = n * np.sign((n * out).sum(1))[:, None]
        t = th[:, None]
        rows = np.stack([a, a + w * bevel + n * t, b - w * (bevel * 0.8 if inner is None else inner) + n * t * 0.85, b, mid - n * t * back], 1)
        p = self.st.grid(name, rows, slot, style, bind, part, closed=True, uv="norm", share=share, dens=dens)
        p.tube_path = [L.vec(q) for q in mid]
        return p

    def sickle(self, name, path, wide, out, thick, slot, style, bind, part, **kw):
        """`blade` along a middle line: wide = half its width per point (positive a side = to the right of the path seen from out)."""
        path = np.asarray(path, float)
        d = unit(np.gradient(path, axis=0))
        o = np.broadcast_to(np.asarray(out, float), path.shape)
        x = unit(np.cross(o, d)) * np.broadcast_to(wide, len(path))[:, None]
        return self.blade(name, path + x, path - x, o, thick, slot, style, bind, part, **kw)

    def gem(self, name, p, dn, r, ln, bind, part, share="gem"):
        """A cut drop: four faces, a point down, a short one up."""
        dn = unit(dn)
        x = unit(np.cross(dn, V(0.2, 0.1, 1)))
        y = np.cross(dn, x)
        rows = np.array([[p + dn * ln * a + (x * math.cos(t) + y * math.sin(t)) * r * k for t in np.linspace(0, 2 * math.pi, 5)[:-1]] for a, k in ((0.62, 0.72), (0.30, 1.0))])
        q = self.st.grid(name, rows, "gleam", "gem", bind, part, closed=True, uv="norm", share=share, inside=p + dn * ln * 0.4, caps=(p + dn * ln, p), dens=2.0)
        q.flat = True
        return q

    def drop(self, name, p, ln, bind, part, r=0.055, size=0.20):
        """A stone on a short chain."""
        p = np.asarray(p, float)
        self.st.tube(name + "_c", [p, p + V(0, -ln, 0)], 0.014, "moon", "chain", bind, part, sides=3, share="dropc", cap=False, dens=1.4)
        self.gem(name, p + V(0, -ln + 0.02, 0), V(0, -1, 0), r, size, bind, part)

    # ------------------------------------------------------------------------------------------------ the moon behind the saddle
    MOON = dict(c=(4.02, 1.20), R=2.20, r=1.80, up=0.50, a0=-60, a1=48)

    def moon_edges(self, sd, n):
        """The two edges of one half of the crescent: arcs of two circles that meet in the horn."""
        q = self.MOON
        th = np.radians(np.linspace(q["a0"], q["a1"], n))
        rho = q["up"] * np.sin(th) + np.sqrt(q["r"] ** 2 - (q["up"] * np.cos(th)) ** 2)
        rho[-1] = q["R"] - 0.02
        cy, cz = q["c"]
        z = cz - 0.10 * np.sin(th) - 0.10 * smooth(0.2, 1.0, np.cos(th))  # dished: it bends forward round the rider
        at = lambda k, z: np.stack([CX + sd * k * np.cos(th), cy + k * np.sin(th), z], -1)  # noqa: E731
        turn = 0.20 * (q["R"] - rho) * smooth(-0.95, -0.2, th)  # its faces look out as well as back: broad from the side too
        return at(np.full(n, q["R"]), z - turn * 0.62), at(rho, z + turn * 0.38), th

    def moon(self):
        b = self.b_cage
        for sd in (-1, 1):
            n = 22
            a, i, th = self.moon_edges(sd, n)
            out = np.stack([sd * 0.60 * np.cos(th), 0.22 + 0 * th, 1 + 0 * th], -1)
            t = 0.075 * np.interp(np.linspace(0, 1, n), (0, 0.6, 1), (1, 0.85, 0.12))
            self.blade(f"moon{sd}", a, i, out, t, "lacq", "moon", b, "Ksiezyc", bevel=0.15, inner=0.36, back=0.8, share="moon", dens=1.6)
            self.clamp(sd, a, i, th, t)
            # clamped to the hip: a dished silver disc on the leather, a strap over the back to the saddle
            m = (a[0] * 0.45 + i[0] * 0.55)
            self.disc(f"boss{sd}", m + V(sd * 0.07, 0.05, 0.11), unit(V(sd * 0.55, 0.30, 1)), 0.25, "disc", b, "Ksiezyc", dome=0.05, th=0.06, dens=1.2)
            self.st.pieces[-1].slot = "moon"
            # bands of silver round the horn
            for j, k in enumerate((7, 14)):
                c, w = (a[k] + i[k]) / 2, np.linalg.norm(i[k] - a[k]) / 2
                d, x = unit(a[k + 1] - a[k - 1]), unit(i[k] - a[k])
                y = unit(np.cross(d, x))
                rows = np.array([[c + d * e + x * gx * (w + 0.030) + y * gy * (t[k] + 0.035) for gx, gy in ((1, 0.4), (0.72, 1), (-0.72, 1), (-1, 0.4), (-1, -0.4), (-0.6, -1), (0.6, -1), (1, -0.4))] for e in (-0.050, 0.0, 0.050)])
                rows[1] += (rows[1] - c) * 0.05
                p = self.st.grid(f"band{sd}{j}", rows, "moon", "silver", b, "Ksiezyc", closed=True, uv="norm", share="band")
                p.tube_path = [L.vec(c - d * 0.05), L.vec(c), L.vec(c + d * 0.05)]
            if self.variant != "v1":  # two torn ribbons of the veil tied to the lower band, blown back
                for j, (k, ln, wd, dx) in enumerate(((7, 1.15, 0.125, 0.10), (8, 0.80, 0.095, 0.16))):
                    p0 = a[k] + (i[k] - a[k]) * 0.12 + V(sd * 0.03, 0.02, 0.07)
                    f = np.linspace(0, 1, 7)
                    mid = p0 + np.stack([sd * (dx * f + 0.035 * np.sin(f * 5 + j)), -ln * f * (1 - 0.12 * f), 0.55 * ln * f ** 1.3 ], -1)
                    wide = wd * np.array([0.55, 0.9, 1.0, 0.95, 1.05, 0.7, 0.10])
                    x = unit(V(sd * 0.75, 0, -0.65))
                    skew = np.array([0, 0.01, -0.01, 0.015, -0.015, 0.03, 0.08])
                    P0 = np.stack([mid - x * wide[:, None] + V(0, 1, 0) * skew[:, None], mid + unit(V(sd * 0.6, 0.1, 0.8)) * 0.035, mid + x * wide[:, None]], 1)[::-1]
                    c = P0.reshape(-1, 3).mean(0)
                    n_ = unit(np.cross(x, V(0, 1, 0.45)))
                    n_ = n_ * np.sign(n_[2])
                    e = np.ones(P0.shape[:2])
                    e[0] = e[:, 0] = e[:, -1] = 0
                    self.st.grid(f"ribbon{sd}{j}", P0, "veil", "ribbon", b, "Krople", uv="norm", inside=c - n_ * 5, share="ribbon").soft = True
                    self.st.grid(f"ribbonin{sd}{j}", P0 - n_ * 0.028 * e[..., None], "veil", "ribbon", b, "Krople", uv="norm", inside=c + n_ * 5, share="ribbon").soft = True
            # stones on chains under the horn
            for j, (k, ln) in enumerate(((4, 0.16), (7, 0.30), (10, 0.18))):
                self.drop(f"drop{sd}{j}", a[k] + V(0, 0.02, 0), ln, b, "Krople")

    CLAMP = -37.0  # where on the crescent the clamp sits, degrees (its nearest free place to the cantle)

    def clamp(self, sd, a, i, th, t):
        """How the moon is held: a forged clamp, 0.26 wide, folded over its inner edge right behind the cantle, two rivets through it, a buckled strap
        from its lug to the saddle. The strap's ends go with what they hold on to."""
        b = self.b_cage
        at = lambda q, g: np.array([np.interp(g, np.degrees(th), q[:, k]) for k in range(3)])  # noqa: E731
        rows = []
        for j, g in enumerate((-3.4, -2.6, 2.6, 3.4)):
            p, q, h = at(a, self.CLAMP + g), at(i, self.CLAMP + g), float(np.interp(self.CLAMP + g, np.degrees(th), t))
            w = p - q
            ln = np.linalg.norm(w)
            x = w / ln  # from the inner edge into the moon
            d = unit(at(i, self.CLAMP + g + 1) - at(i, self.CLAMP + g - 1))
            y = unit(np.cross(d, x))
            y = y * np.sign(y[2])
            k = 1.0 if j in (1, 2) else 0.72
            u, dn = h * 0.90 + 0.050 * k, h * 0.80 + 0.040 * k
            rows.append([q + x * s + y * o for s, o in ((-0.055 * k, -dn * 0.35), (-0.055 * k, h * 0.45), (0.05, u * 0.92), (0.24 * k + 0.05, u + 0.01), (0.27 * k + 0.05, u - 0.05 * k), (0.27 * k + 0.05, -dn), (0.05, -dn))])
            if j == 1:
                o0 = q
            if j == 2:
                mid, xm, ym, um, dm = (q + o0) / 2, x, y, u, d
        rows = np.array(rows)
        p = self.st.grid(f"clamp{sd}", rows, "moon", "forged", b, "Ksiezyc", closed=True, uv="norm", share="clamp", dens=1.8, caps=(rows[0].mean(0), rows[-1].mean(0)))
        p.tube_path = [L.vec(r.mean(0)) for r in rows]
        p.crease = (0, 1, 2, 3, 4, 5, 6)
        for j, s in enumerate((-0.068, 0.068)):
            self.knob(f"clamprivet{sd}{j}", mid + dm * s + xm * 0.215 + ym * (um + 0.010), ym, 0.042, b, "Ksiezyc")
        # the strap: from under the rivets over the inner edge, then along the leather up to the corner of the cantle
        s0 = mid + xm * 0.045 + ym * (um * 0.95 + 0.010)
        s1 = mid - xm * 0.085 + ym * (um * 0.35 + 0.02)
        ang = math.degrees(math.atan2(abs(s1[0] - CX), s1[1] - self.YC))
        path, nn = [s0, s1], [ym, unit(ym - xm * 0.8)]
        for f, off in ((0.35, 0.085), (0.68, 0.075), (1.0, 0.075)):
            q, n = self.br(s1[2] + (0.93 - s1[2]) * f, sd * (ang + (47 - ang) * f), off)
            path.append(q)
            nn.append(n)
        path, nn = np.array(path), np.array(nn)
        end0, end1 = path[1], path[-1]

        def bind(pos):
            k = np.clip(((pos - end0) @ (end1 - end0)) / ((end1 - end0) @ (end1 - end0)), 0, 1)[:, None]
            return self.b_cage(pos) * (1 - k) + self.b_saddle(pos) * k
        bind.keep = self.croup_top
        d = unit(np.gradient(path, axis=0))
        x = unit(np.cross(d, nn))
        nn = unit(np.cross(x, d))
        P0 = np.stack([path - x * 0.062, path + x * 0.062], 1)
        self.st.plate(f"clampstrap{sd}", P0, "night", "holdstrap", bind, "Ksiezyc", np.repeat(nn[:, None], 2, 1), thick=0.035, dens=1.7)
        self.buckle(f"clampbuckle{sd}", (path[2] + path[3]) / 2 + (nn[2] + nn[3]) * 0.018, nn[2] + nn[3], path[3] - path[2], 0.17, bind, "Ksiezyc")
        self.knob(f"clampend{sd}", path[-1] + nn[-1] * 0.004 - d[-1] * 0.05, nn[-1], 0.036, bind, "Ksiezyc")

    # ------------------------------------------------------------------------------------------------ croup
    #  v at the spine, how far out the point stands, its height, how far back, half width
    SICKLES = ((0.36, 1.66, 2.62, 1.26, 0.195), (0.55, 1.58, 2.40, 1.20, 0.182), (0.73, 1.47, 2.20, 1.10, 0.165))

    def forge(self, name, path, wide, out, thick, style, bind, part, share):
        """A forged sickle: a thick square spine on the outside of its curve, a flat face, a broad bevel ground down to an edge on the inside."""
        path = np.asarray(path, float)
        d = unit(np.gradient(path, axis=0))
        n = unit(out - d * (out * d).sum(1)[:, None])
        x = np.cross(n, d) * np.asarray(wide)[:, None]
        bend = np.gradient(d, axis=0)[len(d) // 2:-1].sum(0)
        x = x * np.sign((x[len(d) // 2:-1].sum(0)) @ bend)  # toward the inside of the hook
        a, w, t = path - x, 2 * x, np.asarray(thick)[:, None] * n
        rows = np.stack([a + w, a + w * 0.70 + t, a + w * 0.12 + t * 1.25, a + t * 0.70, a + w * 0.03 - t * 0.75, a + w * 0.55 - t * 0.55], 1)
        p = self.st.grid(name, rows, "lacq", style, bind, part, closed=True, uv="norm", share=share, dens=1.35)
        p.tube_path = [L.vec(q) for q in a + w * 0.45]
        p.crease = (0, 1, 2, 3, 4)
        return rows, d

    def rump(self):
        """Three forged sickles a side, each over the next one behind: out of a silver ferrule by the spine over the hip, then round and up into a
        hooked point."""
        from scipy.ndimage import gaussian_filter1d
        for sd in (-1, 1):
            for i, (v, x, y, bk, w) in enumerate(self.SICKLES):
                p = [self.cr(v, 0.10 * sd, 0.12)[0], self.cr(v + 0.03, 0.32 * sd, 0.14)[0], self.cr(min(v + 0.12, 0.9), 0.52 * sd, 0.19)[0]]
                r, m = p[0], p[2]
                z = r[2] + bk
                p += [V(CX + sd * (x - 0.42), y - 0.12, m[2] + (z - m[2]) * 0.40), V(CX + sd * (x - 0.17), y - 0.34, m[2] + (z - m[2]) * 0.72),
                      V(CX + sd * (x + 0.01), y - 0.22, m[2] + (z - m[2]) * 0.97), V(CX + sd * (x + 0.02), y + 0.06, z + 0.14)]
                p = gaussian_filter1d(spline(p, 53), 3.0, axis=0, mode="nearest")
                k = np.array([0, 0.12, 0.24, 0.29, 0.345, 0.43, 0.52, 0.61, 0.70, 0.78, 0.86, 0.93, 1])
                p = np.stack([np.interp(k * 52, np.arange(53), p[:, c]) for c in range(3)], -1)
                c = V(CX, 2.4, p[:, 2].mean())
                out = unit((p - c) * V(1, 1, 0.25))
                rows, d = self.forge(f"sick{sd}{i}", p, w * np.interp(k, (0, 0.29, 0.345, 0.43, 0.56, 0.78, 0.92, 1), (0.32, 0.34, 0.86, 1.0, 0.98, 0.66, 0.30, 0.01)), out,
                                     0.072 * np.interp(k, (0, 0.8, 1), (1, 0.85, 0.12)), f"sick{i}", self.b_cage, "Ostrza", f"sick{i}")
                j = 3  # the ferrule: before it the tang, after it the blade
                c = rows[j].mean(0)
                ring = np.array([[c + (q - c) * (1.22 + h) + unit(q - c) * 0.014 + d[j] * e for q in rows[j]] for e, h in ((-0.075, 0.0), (-0.045, 0.22), (0.045, 0.22), (0.075, 0.0))])
                q = self.st.grid(f"sickband{sd}{i}", ring, "moon", "forged", self.b_cage, "Ostrza", closed=True, uv="norm", share="sickband", dens=1.6)
                q.tube_path = [L.vec(c + d[j] * e) for e in (-0.075, -0.045, 0.045, 0.075)]
        # the strap down the spine they are riveted to
        v = np.linspace(0.04, 0.86, 8)
        rows, nn = [], []
        for t in (-0.10, -0.05, 0.05, 0.10):
            q, n = self.cr(np.clip(v, 0, 1), t, 0.145 - 0.02 * abs(t) * 10)
            rows.append(q)
            nn.append(n)
        self.st.plate("ridge", np.array(rows), "night", "belt", self.b_cage, "Ostrza", np.array(nn), thick=0.05, dens=1.0)
        for i, q in enumerate(self.SICKLES):
            p, n = self.cr(q[0], 0.0, 0.150)
            self.knob(f"stud{i}", p, n, 0.075, self.b_cage, "Ostrza")

    def knob(self, name, p, n, r, bind, part):
        n = unit(n)
        x = unit(np.cross(n, V(0, 0.2, 1)))
        y = np.cross(n, x)
        t = np.linspace(0, 2 * math.pi, 7)[:-1]
        rows = np.array([[p + (x * math.cos(a) + y * math.sin(a)) * r * k + n * h for a in t] for k, h in ((1, -0.01), (0.92, 0.025), (0.5, 0.05))])
        self.st.grid(name, rows, "moon", "silver", bind, part, closed=True, uv="norm", inside=p, share="stud", caps=(None, p + n * 0.06), dens=1.6)

    def crupper(self):
        """A hide over the rump under everything: it covers the red plates behind the saddle."""
        v, t = np.linspace(-0.12, 0.80, 8), np.linspace(-0.74, 0.74, 13)
        rows, nn = [], []
        for a in v:
            w = np.interp(a, (0, 0.5, 0.8), (1, 0.9, 0.55))
            q, n = self.cr(max(a, 0), t * w, 0.030)
            rows.append(q + V(0, 0, min(a, 0)))
            nn.append(n)
        self.st.plate("crupper", np.array(rows), "night", "crupper", self.b_croup, "Zad", np.array(nn), thick=0.035, sides="tlr", dens=0.6)

    def veil(self):
        """The torn caparison, two cloths deep: from under the blades over the hip, then straight down past the thigh, the hems in long
        shreds; the under cloth is darker and longer."""
        for sd in (-1, 1):
            for lay, (o, v0, v1, low, tag) in enumerate(((0.0, 0.10, 0.86, 0.0, "veil"), (-0.030, 0.09, 0.92, -0.26, "under"))):
                r = np.random.default_rng(31 + sd + 7 * lay)
                n = 19 if not lay else 15
                v = np.linspace(v0, v1, n)
                up = np.stack([self.cr(v, t * sd, o + q)[0] for t, q in ((0.14, 0.055), (0.34, 0.060), (0.56, 0.070))])
                long_ = np.array([(0.0, 0.75, 0.2, 1.0, 0.1, 0.6)[(i + 2 * lay) % 6] for i in range(n)]) + r.uniform(-0.12, 0.12, n)
                z = up[2, :, 2] + np.linspace(0.02, 0.25, n)
                x = np.maximum(np.abs(up[2, :, 0] - CX) + 0.05, np.interp(v, (0, 0.4, 0.86), (1.10, 1.17, 1.02)) + o * 1.3)
                hem = np.interp(v, (0, 0.25, 0.6, 0.86), (1.90, 1.55, 1.42, 1.65)) - 0.46 * (long_ - 0.4) + low
                wave = 0.045 * np.sin(np.arange(n) * 1.55 + sd + lay)
                rows = [up[0], up[1], up[2]] if not lay else [up[1], up[2]]
                for f in (0.36, 0.70, 1.0):
                    y = up[2, :, 1] + (hem - up[2, :, 1]) * f
                    lean = np.gradient(long_) * 0.03 * f  # each shred draws together to its point
                    rows.append(np.stack([CX + sd * (x + wave * f * (1 if not lay else 0.5) + 0.05 * f), y, z + 0.16 * f ** 2 + lean], -1))
                P0 = np.array(rows)[::-1]
                N = L.grid_normals(P0, V(sd, 0.35, 0.1))
                mid = P0.reshape(-1, 3).mean(0)
                self.st.grid(f"{tag}{sd}", P0, "veil", tag, self.b_veil, "Welon", uv="norm", inside=mid - V(sd * 6, 2, 0), share=tag)
                edge = np.ones(P0.shape[:2])
                edge[0] = edge[:, 0] = edge[:, -1] = 0.0
                q = self.st.grid(f"{tag}in{sd}", P0 - N * 0.024 * edge[..., None], "veil", "veilin", self.b_veil, "Welon", uv="norm", inside=mid + V(sd * 6, 2, 0), share=tag + "in", dens=0.45)
                q.turned = np.ones(P0.shape[0] * n, bool)

    # ------------------------------------------------------------------------------------------------ shoulders
    #  height of the horns' line, z from .. to, how far the belly of the crescent hangs, its inner edge, off the skin
    LAMES = ((3.74, -1.98, -1.20, 0.60, 0.14, 0.115), (3.39, -2.06, -1.21, 0.60, 0.14, 0.085), (3.04, -2.06, -1.22, 0.56, 0.14, 0.060))

    def sway(self, sd, q, k):
        """How the shoulder carries a plate (see BoneWarg.sway): the front half with the leg, the rear mostly with the body."""
        w = self.rigid(V(sd, 2.4, -1.3), self.shoulder_skin, 60)(np.zeros((1, 3)))[0]
        leg = np.zeros_like(w)
        leg[w.argmax()] = 1
        body = self.rigid(V(sd, 3.6, -1.3), self.shoulder_skin, 60)(np.zeros((1, 3)))[0] * (1 - leg)
        a = np.clip(0.33 - 0.13 * np.asarray(q, float) + 0.03 * k, 0, 1)[..., None]
        return body / body.sum() * (1 - a) + leg * a

    def pauldron(self):
        """Three crescents a shoulder, horns up, each over the one below; the rear horn sweeps up and stands off."""
        for sd in (-1, 1):
            for k, (top, z0, z1, deep, inner, off) in reversed(list(enumerate(self.LAMES))):
                n = 11
                q = np.linspace(-1, 1, n)
                z = (z0 + z1) / 2 + q * (z1 - z0) / 2
                horn = top + 0.05 * q - 0.10 * smooth(0.2, 1.0, -q)
                e = 1 - np.abs(q) ** 2.2
                yo, yi = horn - deep * e, horn - inner * e  # outer (lower) and inner (upper) edge
                yi[[0, -1]] += 0.012

                def sm(y, o):  # one even bow, whatever the body does
                    s, _ = self.sh(sd, y, z, o)
                    x = np.polyval(np.polyfit(q, s[:, 0] * sd, 2), q)
                    return x + 0.7 * max(0, (s[:, 0] * sd - x).max())
                xi = sm(yi, off + 0.02)
                xo = np.maximum(sm(yo, off + 0.075), xi + 0.045)
                rise = 0.10 * smooth(0.35, 1.0, q) + 0.05 * smooth(0.5, 1.0, -q)
                a = np.stack([sd * (xo + rise), yo, z], -1)
                i = np.stack([sd * (xi + rise), yi, z], -1)

                def bind(pos, k=k, mid=(z0 + z1) / 2, half=(z1 - z0) / 2, sd=sd):
                    return self.sway(sd, np.clip((pos[:, 2] - mid) / half, -1, 1), k)
                bind.keep = self.shoulder_skin
                self.blade(f"lame{sd}{k}", a, i, V(sd, 0.15, 0), 0.050 * np.interp(np.abs(q), (0, 0.7, 1), (1, 0.8, 0.2)), "lacq", f"lame{k}", bind, "Naramienniki", share=f"lame{k}", bevel=0.20, back=0.35, dens=1.1)
                for j, u in enumerate((-0.45, 0.45)):  # rivets through the upper part
                    m = int(np.argmin(np.abs(q - u)))
                    self.knob(f"lamestud{sd}{k}{j}", a[m] * 0.32 + i[m] * 0.68 + V(sd * 0.045, 0, 0), V(sd, 0.2, 0), 0.036, bind, "Naramienniki")

    # ------------------------------------------------------------------------------------------------ chest and head
    def crescent(self, name, c, up, n, R, bind, part, slot="moon", style="cres", spread=128, thick=0.04, m=15, share=None):
        """A small crescent, horns up: R its outer radius."""
        up, n = unit(up), unit(n)
        x = np.cross(up, n)
        th = np.radians(np.linspace(-90 - spread, -90 + spread, m))
        ax = lambda k, s: c + x * (np.cos(th) * k)[:, None] + up * (np.sin(th) * k + s)[:, None]  # noqa: E731
        f = np.abs(np.linspace(-1, 1, m))
        w = R * 0.40 * (1 - f ** 1.8) + 0.004
        return self.blade(name, ax(np.full(m, R), 0), ax(R - w, 0), n, thick * np.interp(f, (0, 0.8, 1), (1, 0.7, 0.2)), slot, style, bind, part, bevel=0.3, back=0.4, share=share, dens=1.3)

    def breast(self):
        """A silver crescent on the collar with a moonstone between its horns, two chains with stones from shoulder to shoulder."""
        b = self.rigid(self.yk(0.05, 180)[0], self.yoke_skin, 60)
        p, n = self.yk(0.10, 180.0, 0.15)
        n = unit(V(0, n[1] * 0.3 + 0.15, n[2]))
        up = unit(V(0, 1, 0) - n * n[1])
        self.crescent("cres", p, up, n, 0.36, b, "Napiersnik", thick=0.055)
        self.gem("cresgem", p + up * 0.17 + n * 0.03, -up, 0.095, 0.30, b, "Napiersnik", share="biggem")
        for j, (s0, sag, m, ln) in enumerate(((0.10, 0.02, 7, 0.05), (-0.06, 0.13, 6, 0.06))):
            f = np.linspace(121 + 6 * j, 239 - 6 * j, 13)
            g = np.where(f > 180, f - 360, f)
            q = np.linspace(-1, 1, 13)
            path, _ = self.yk(s0, g, 0.135 + 0.08 * j)
            path = path + V(0, -1, 0) * (sag * (1 - q ** 2))[:, None]
            bind = L.surface_bind(self.st, self.yoke_skin, 60)
            self.st.tube(f"brc{j}", path, 0.020, "moon", "chain", bind, "Napiersnik", sides=4, share="brchain", dens=1.0)
            for i, u in enumerate(np.linspace(-0.80, 0.80, m)):
                if j == 0 and abs(u) < 0.2:
                    continue
                c = np.array([np.interp(u, q, path[:, k]) for k in range(3)])
                self.gem(f"brg{j}{i}", c + V(0, 0.0, -0.01), V(0, -1, 0), 0.036, 0.15 + 0.06 * (1 - abs(u)), bind, "Napiersnik")

    def mask(self):
        """A lacquered plate down the warg's brow to a point on its nose, a silver crescent standing on it."""
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        from scipy.ndimage import gaussian_filter1d
        b, m = self.b_head, self.st.m
        tri = L.face_mask(m, m.vgroup == "head")
        bv = BVHTree.FromPolygons([Vector(q) for q in m.pos.tolist()], tri.tolist())

        def top(x, z):  # the skin's height, the highest within 0.05
            y = [bv.ray_cast(Vector((x + i, 6, z + j)), Vector((0, -1, 0)))[0] for i in (-0.04, 0, 0.04) for j in (-0.05, 0, 0.05)]
            return max((q[1] for q in y if q is not None), default=np.nan)
        z = np.array([-3.70, -3.56, -3.40, -3.24, -3.08, -2.92, -2.74, -2.56, -2.40, -2.26])
        w = np.array([0.050, 0.105, 0.130, 0.170, 0.280, 0.350, 0.375, 0.330, 0.220, 0.060])
        g = np.linspace(-1, 1, 9)
        x = np.outer(w, g)
        y = np.array([[top(CX + a, c) for a in r] for r, c in zip(x, z)])
        y = np.where(np.isnan(y), np.nanmin(y, 1, keepdims=True) - 0.04, y)
        y = np.maximum(y, (y + y[:, ::-1]) / 2)
        y = np.maximum(gaussian_filter1d(gaussian_filter1d(y, 0.9, axis=0, mode="nearest"), 0.8, axis=1, mode="nearest"), y - 0.02)
        dome = 0.055 + (0.075 * (1 - np.abs(g)) ** 1.0)[None] * np.interp(z, (-3.7, -3.0, -2.26), (0.45, 1, 0.8))[:, None] - 0.05 * (np.abs(g) ** 6)[None]
        rows = np.stack([CX + x, y + dome, np.repeat(z[:, None], 9, 1) + 0.05 * np.abs(g)[None] ** 2], -1)
        N = L.grid_normals(rows, V(0, 1, 0))
        self.st.plate("mask", rows, "lacq", "mask", b, "Naczolek", N, thick=0.055, dens=1.7)
        c = rows[6, 4]
        up = unit(V(0, 1, 0.12))
        self.crescent("brow", c + up * 0.37, up, unit(V(0, 0.25, -1)), 0.42, b, "Naczolek", spread=124, thick=0.055, m=15)
        self.gem("browgem", c + V(0, 0.30, -0.06), V(0, -1, -0.15), 0.085, 0.28, b, "Naczolek", share="biggem")
        for sd in (-1, 1):  # riveted at its two corners by the ears
            self.knob(f"maskstud{sd}", rows[6, 4 + 3 * sd] + V(0, 0.005, 0), unit(V(sd * 0.5, 1, 0)), 0.055, b, "Naczolek")

    def claws(self):
        """The warg's own grey spikes that stand up through the leather of the withers are cased in dark silver, on their own shape."""
        m, lab = self.st.m, self.lab
        for k in np.unique(lab[self.spike]):
            on = lab == k
            q = m.pos[on]
            if not (-1.25 < q[:, 2].min() and q[:, 2].max() < -0.5 and q[:, 1].min() > 3.4):
                continue
            P0, F, b = self.skin_of(on, 0.014)
            p = self.st.solid(f"claw{k}", P0, F, "moon", "claw", b, "Pazury", dens=0.8)
            p.two_sided = False

    def fitted(self, baked, frames):
        """The fit may move single plates of a shoulder: a side moves out as one, by as much as its middle plate needs."""
        names = [p.name for p in self.st.pieces]
        for sd in (-1, 1):
            on = [[baked.piece == i for i, n in enumerate(names) if n.startswith((f"lame{sd}{k}", f"lamestud{sd}{k}"))] for k in range(3)]
            out = [max(((baked.rest[q] - self.start[q]).mean(0)[0] * sd for q in row), default=0) for row in on]
            most = 0.0
            for k in (2, 1, 0):  # each at least as far as the one it covers
                most = float(np.clip(max(out[k], most), 0, 0.10))
                for q in on[k]:
                    baked.rest[q] = self.start[q] + V(sd * most, 0, 0)
                print("shoulder", sd, k, round(out[k], 3), "->", round(most, 3))
        L.set_points(baked.ob, baked.rest)
        baked.sharpen(baked.ob.data)

    def signature(self):
        self.b_veil = self.b_cage
        self.moon()
        self.crupper()
        self.veil()
        self.rump()
        self.pauldron()
        self.breast()
        self.mask()
        self.claws()

    def build(self):
        st = super().build()
        for p in st.pieces:
            if p.style in ("cantle", "pommel", "bowrim", "stirrup", "tread"):
                p.slot = "moon"
            elif p.slot == "hide":
                p.slot = "night"
            if p.style == "pommel":
                p.dens = 2.2
        return st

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
            for key in ("em", "steel", "keen", "pale", "hem"):
                if key in cv.__dict__:
                    a = cv.__dict__[key].astype(np.float32).reshape(h, 2, w, 2).mean((1, 3))
                    y0, x0 = max(0, y - 3), max(0, x - 3)  # (with a bleed, like the colour)
                    a = np.pad(a, 3, mode="edge")[y0 - y + 3:, x0 - x + 3:]
                    m = out.setdefault(key, np.zeros((L.ATLAS, L.ATLAS), np.float32))
                    s = m[y0:y0 + a.shape[0], x0:x0 + a.shape[1]]
                    s[:] = a[:s.shape[0], :s.shape[1]]
        return out

    def finish(self, paths):
        """What glows is no metal and never dark; the sickles and clamps are steel (more metal, a polished edge); pale moon and hems are no mirror, or
        they go dark at dusk. Writes `_emisja.png`: the runes and rings white, the stones at half, the silver edges and the pale
        half of the moon faint, for an emissive map."""
        from PIL import Image
        m = {k: v[..., None] for k, v in self.maps().items()}
        col = np.asarray(Image.open(paths[0]).convert("RGB"), np.float32) / 255
        mr = np.asarray(Image.open(paths[2]).convert("RGB"), np.float32) / 255
        r, g, b = col[..., 0], col[..., 1], col[..., 2]
        gem = (smooth(0.20, 0.36, b - g) * smooth(0.55, 0.80, b))[..., None]  # (the cut stones)
        k = np.maximum(np.maximum(m["em"], gem), 0)
        out = np.clip(col * (1 + 0.18 * k) + 0.03 * k, 0, 1)
        put = lambda a, k, rough, metal: a * (1 - k) + np.array([0, rough, metal]) * k  # noqa: E731
        pale = (smooth(0.62, 0.78, out.mean(2)) * smooth(0.32, 0.22, mr[..., 2]))[..., None]
        mr = put(mr, pale, 0.60, 0.0)
        mr = put(mr, m["pale"], 0.52, 0.10)
        mr = put(mr, m["steel"], 0.44, 0.70)
        mr = put(mr, m["keen"], 0.40, 0.05)
        mr = put(mr, m["hem"], 0.60, 0.0)
        mr = put(mr, k, 0.70, 0.0)
        glow = np.max([m["em"], 0.55 * gem, 0.18 * m["keen"], 0.18 * m["hem"], 0.10 * m["pale"]], 0)
        Image.fromarray((glow[..., 0] * 255 + 0.5).astype(np.uint8), "L").save(paths[0].replace("_atlas", "_emisja"))
        Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGB").save(paths[0])
        Image.fromarray((np.clip(mr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(paths[2])


NOT_WORN = ("Ksiezyc", "Krople", "Ostrza", "Strzemiona", "Naczolek", "Pazury", "Napiersnik")
CLOSE = [("ksiezyc za siodlem", 165, 24, (0, 3.6, 1.2), 5.0), ("ostrza i welon", 130, 20, (0.4, 2.7, 1.5), 3.2), ("naramiennik", 75, 8, (0.9, 3.05, -1.5), 2.2),
         ("siodlo i strzemie", 90, 14, (0.6, 3.1, 0.1), 2.6), ("naczolek", 32, 14, (0, 4.35, -2.8), 2.2), ("piers", 8, 4, (0, 2.6, -2.3), 2.2),
         ("mocowanie ksiezyca", 172, 30, (0.86, 3.2, 1.1), 1.3), ("sierpy z boku", 100, 10, (0.6, 2.55, 1.6), 2.4),
         ("kula z przodu siodla", 25, 28, (0, 3.95, -0.3), 1.0), ("twarz ksiezyca", 172, 10, (1.55, 3.9, 1.1), 2.6)]

if __name__ == "__main__":
    B.run(ShadowWarg, styles, "gear_mountskin_warg_shadow", "Cienisty Warg", "art/mounts/gear/gear_mountskin_warg_shadow.glb", "v3", close=CLOSE, not_worn=NOT_WORN, beside="przy ksiezycu", wide=8.6, icon=7.0, icon_mid=(0.0, 3.0, 0.05))
