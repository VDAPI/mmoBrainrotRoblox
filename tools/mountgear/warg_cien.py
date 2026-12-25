"""Cienisty Warg (postac.warg_cien, mountskin_warg_shadow): the beast of a night spirit, the dearest warg set. Signature: a great
crescent moon stands behind the saddle, clamped to both hips, its horns rise on both sides of the rider and past any cape;
violet-black lacquered sickle blades sweep back over the rump, a torn veil hangs under them. Silver rims part the dark layers,
runes let into lacquer glow (painted: the gear of a mount has no Neon; the look's own wisps and this paint carry the light).

  MG_LIBS=<scipy folder> LUNE=<lune> python -I warg_cien.py --variant v2 --out DIR [--only sheet,close,...] [--fast]

v1 = the bare crescent, v2 = with torn ribbons of the veil on its horns. Saddle, girth, stirrups and the leather over the old red harness come from warg_baza.py."""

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


def shine(cv, d, w):
    """Light let into the lacquer: a white-violet core, a violet bed, a haze round it. d = distance from the line."""
    cv.img = L.mix(cv.img, GLOW_D, np.exp(-(d / (w * 3.4)) ** 2) * 0.75)
    cv.img = L.mix(cv.img, GLOW, smooth(w * 1.5, w * 0.9, d))
    cv.img = L.mix(cv.img, GLOW_E, smooth(w * 0.85, w * 0.30, d))
    cv.hgt = cv.hgt - 0.8 * smooth(w * 1.5, w, d)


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


def lay_moonlit():
    """The moon's inner half: pale moon metal with its seas, brightest along the inner edge; the back carries a line of light."""
    def f(cv):
        r = np.random.default_rng(77)
        n = P.value_noise(cv.h, cv.w, max(5, cv.ppu * 0.10), r)
        q = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.03), r)
        cv.img = L.mix(cv.img, "#6A48A8", 0.35 * smooth(0.12, 0.18, cv.U) * smooth(0.41, 0.36, cv.U))
        k = smooth(0.395, 0.405, cv.U) * smooth(0.665, 0.655, cv.U)
        c = L.mix(np.broadcast_to(P.hexf("#DAD1F6"), cv.img.shape).astype(np.float32), "#9C86CE", 0.62 * smooth(0.10, 0.60, n + 0.25 * q) * smooth(0.56, 0.48, cv.U))
        c = L.mix(c, "#F6F2FF", smooth(0.45, 0.56, cv.U + 0.02 * n))
        cv.img = cv.img * (1 - k[..., None]) + c * k[..., None]
        cv.mul(1 - 0.75 * np.exp(-((cv.U - 0.398) / 0.007) ** 2))
        cv.hgt = cv.hgt * (1 - k) - 0.10 * k * smooth(0.05, 0.5, n)
        t = smooth(0.04, 0.10, cv.V) * smooth(0.95, 0.88, cv.V)
        shine(cv, np.abs(cv.U - 0.79) * cv.W + 0.1 * (1 - t), 0.014)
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


def lay_phases(n=5, r=0.062, pitch=0.21):
    """The moon's phases along a bow: new, crescent, full, crescent, new; the full one glows."""
    def f(cv):
        y = cv.sv - cv.H * 0.60
        cv.img = L.mix(cv.img, LACQ_D, 0.88 * smooth(0.032, 0.040, np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge)))
        for i in range(n):
            k = i - (n - 1) // 2
            x = cv.su - k * pitch
            d = np.hypot(x, y)
            disc = smooth(r + 0.004, r - 0.004, d)
            if k == 0:
                shine(cv, np.clip(d - r * 0.75, 0, None), 0.020)
                continue
            bite = smooth(r * 0.92 + 0.004, r * 0.92 - 0.004, np.hypot(x + np.sign(k) * r * (0.55 if abs(k) == 1 else 0.30), y))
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
        cv.img = L.mix(cv.img, "#CDBBF7", 0.65 * smooth(0.035, 0.0, cv.V + 0.012 * q) * bright)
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
    st["moon"] = dict(lacquer(1, 1.45, rune=(0.085, 0.12, 0.74, 0.060), line=None, face=0.36, w=0.016), layers=[lay_blade(1, (0.085, 0.12, 0.74, 0.060), None, 0.36, w=0.016), lay_moonlit()])
    for k in range(3):
        st["sick%d" % k] = lacquer(10 + k, 1.0, line=0.72 if k != 1 else None, face=0.30, w=0.008, glint=0.25, inner_rim=0.45, outer_rim=1.35)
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
    st["bowrim"] = silver(9, dark=0.2)
    st["cantle"] = silver(10, [lay_phases()])
    st["pommel"] = dict(silver(11), layers=[lay_silver(11), lay_crown()])
    st["stirrup"] = dict(silver(12), layers=[lay_silver(12, 0.9), lambda cv: cv.mul(np.full_like(cv.V, 0.55))])
    st["tread"] = dict(silver(13), layers=[lay_silver(13, 1.0), lambda cv: cv.mul(np.full_like(cv.V, 0.42))])
    st["buckle"] = st.get("buckle", silver(14))
    return st


def lay_crown():
    """The knob: a moonstone set in silver claws."""
    def f(cv):
        k = smooth(0.62, 0.70, cv.V)
        claw = np.abs(np.modf(cv.U * 4)[0] - 0.5) * 2 > 0.62
        k = k * (1 - claw * smooth(0.95, 0.80, cv.V))
        cv.img = L.mix(cv.img, GLOW, k)
        cv.img = L.mix(cv.img, GLOW_E, k * smooth(0.72, 1.0, cv.V))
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


class ShadowWarg(B.WargSet):
    def __init__(self, variant):
        super().__init__()
        self.variant = variant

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
            self.blade(f"moon{sd}", a, i, out, t, "lacq", "moon", b, "Ksiezyc", bevel=0.15, inner=0.36, back=0.8, share="moon")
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

    # ------------------------------------------------------------------------------------------------ croup
    #  v at the spine, how far out the point stands, its height, how far back, half width
    SICKLES = ((0.30, 1.58, 2.46, 1.30, 0.26), (0.50, 1.48, 2.24, 1.20, 0.25), (0.70, 1.26, 2.08, 1.02, 0.21))

    def rump(self):
        """Three sickle blades a side, each over the next one behind, sweep from the spine over the hip and out past it, points up."""
        from scipy.ndimage import gaussian_filter1d
        for sd in (-1, 1):
            for i, (v, x, y, bk, w) in enumerate(self.SICKLES):
                p = [self.cr(v, 0.10 * sd, 0.10)[0], self.cr(v + 0.03, 0.32 * sd, 0.12)[0], self.cr(min(v + 0.14, 0.9), 0.52 * sd, 0.17)[0]]
                r, m = p[0], p[2]
                p += [V(CX + sd * (x - 0.17), y - 0.02, m[2] + (r[2] + bk - m[2]) * 0.50), V(CX + sd * x, y + 0.13, r[2] + bk + 0.10)]
                p = gaussian_filter1d(np.vstack([np.repeat(p[:1], 0, 0), spline(p, 41)]), 4.5, axis=0, mode="nearest")[np.linspace(0, 40, 11).astype(int)]
                c = V(CX, 2.4, p[:, 2].mean())
                out = unit((p - c) * V(1, 1, 0.25))
                k = np.linspace(0, 1, 11)
                self.sickle(f"sick{sd}{i}", p, sd * w * np.interp(k, (0, 0.15, 0.48, 0.78, 1), (0.34, 0.72, 1.0, 0.56, 0.03)), out, 0.050 * np.interp(k, (0, 0.8, 1), (1, 0.8, 0.2)),
                            "lacq", f"sick{i}", self.b_cage, "Ostrza", share=f"sick{i}")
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
        return st

    def finish(self, paths):
        """What glows is no metal and never dark: its shade from the bake goes, its shine too."""
        from PIL import Image
        col = np.asarray(Image.open(paths[0]).convert("RGB"), np.float32) / 255
        mr = np.asarray(Image.open(paths[2]).convert("RGB"), np.float32) / 255
        r, g, b = col[..., 0], col[..., 1], col[..., 2]
        k = smooth(0.20, 0.36, b - g) * smooth(0.55, 0.80, b)
        k = K.blur(k.astype(np.float32), 0.6)[..., None]
        out = np.clip(col * (1 + 0.18 * k) + 0.03 * k, 0, 1)
        mr = mr * (1 - k) + np.array([0, 0.70, 0.0]) * k
        pale = (smooth(0.62, 0.78, out.mean(2)) * smooth(0.32, 0.22, mr[..., 2]))[..., None]  # (the moon's own face: no mirror, or it goes dark at dusk)
        mr = mr * (1 - pale) + np.array([0, 0.60, 0.0]) * pale
        Image.fromarray((out[..., :1] * 0 + k * 255 + 0.5).astype(np.uint8)[..., 0], "L").save(paths[0].replace("_atlas", "_emisja"))  # what glows, for an emissive map
        Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGB").save(paths[0])
        Image.fromarray((np.clip(mr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(paths[2])


NOT_WORN = ("Ksiezyc", "Krople", "Ostrza", "Strzemiona", "Naczolek", "Pazury", "Napiersnik")
CLOSE = [("ksiezyc za siodlem", 165, 24, (0, 3.6, 1.2), 5.0), ("ostrza i welon", 130, 20, (0.4, 2.7, 1.5), 3.2), ("naramiennik", 75, 8, (0.9, 3.05, -1.5), 2.2),
         ("siodlo i strzemie", 90, 14, (0.6, 3.1, 0.1), 2.6), ("naczolek", 32, 14, (0, 4.35, -2.8), 2.2), ("piers", 8, 4, (0, 2.6, -2.3), 2.2),
         ("mocowanie ksiezyca", 185, 48, (0, 3.2, 1.4), 2.6), ("welon z boku", 90, 4, (0.6, 2.2, 1.5), 2.4)]

if __name__ == "__main__":
    B.run(ShadowWarg, styles, "gear_mountskin_warg_shadow", "Cienisty Warg", "art/mounts/gear/gear_mountskin_warg_shadow.glb", "v2", close=CLOSE, not_worn=NOT_WORN, beside="przy ksiezycu", wide=8.6, icon=7.0, icon_mid=(0.0, 3.0, 0.05))
